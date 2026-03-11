"""Main QQ Bot client for handling WebSocket connection and events."""

import asyncio
import json
import httpx
import websockets
import base64
import random
import time
from .config import QQBOT_APP_ID, QQBOT_APP_SECRET, API_BASE_URL, TOKEN_URL
from .manus_client import ManusClient
from .session_manager import SessionManager

class QQBotClient:
    """Handles the connection to the QQ Bot WebSocket gateway and message processing."""

    def __init__(self, manus_client: ManusClient, session_manager: SessionManager):
        self.app_id = QQBOT_APP_ID
        self.app_secret = QQBOT_APP_SECRET
        self.manus_client = manus_client
        self.session_manager = session_manager
        self.http_client = httpx.AsyncClient(timeout=60.0)
        self.ws = None
        self.access_token = None
        self.token_expires_at = 0
        self.heartbeat_interval = 0
        self.session_id = None
        self.last_seq = None

    async def start(self):
        """Starts the bot client, gets the gateway URL, and connects."""
        while True:
            try:
                await self._refresh_access_token()
                gateway_url = await self._get_gateway_url()
                await self._connect(gateway_url)
            except Exception as e:
                print(f"An error occurred in the main loop: {e}")
                await asyncio.sleep(10) # Wait before retrying

    async def _refresh_access_token(self):
        """Refreshes the OAuth2 access token for the QQ Bot API."""
        if self.access_token and self.token_expires_at > asyncio.get_event_loop().time():
            return
        
        print("Refreshing access token...")
        data = {"appId": self.app_id, "clientSecret": self.app_secret}
        response = await self.http_client.post(TOKEN_URL, json=data)
        response.raise_for_status()
        token_data = response.json()
        self.access_token = token_data["access_token"]
        self.token_expires_at = asyncio.get_event_loop().time() + int(token_data["expires_in"]) - 300
        print("Access token refreshed.")

    async def _get_gateway_url(self) -> str:
        """Gets the WebSocket gateway URL."""
        headers = {"Authorization": f"QQBot {self.access_token}"}
        response = await self.http_client.get(f"{API_BASE_URL}/gateway", headers=headers)
        response.raise_for_status()
        return response.json()["url"]

    async def _connect(self, gateway_url: str):
        """Connects to the WebSocket gateway and handles the event loop."""
        async with websockets.connect(gateway_url) as ws:
            self.ws = ws
            print("WebSocket connection established.")
            while True:
                message = await ws.recv()
                await self._handle_message(json.loads(message))

    async def _handle_message(self, payload: dict):
        """Routes incoming WebSocket payloads based on their opcode."""
        op = payload.get("op")
        if op == 0:  # Dispatch
            self.last_seq = payload.get("s")
            event_type = payload.get("t")
            if event_type in ["AT_MESSAGE_CREATE", "DIRECT_MESSAGE_CREATE", "C2C_MESSAGE_CREATE", "GROUP_AT_MESSAGE_CREATE"]:
                asyncio.create_task(self._handle_user_message(payload["d"]))
            elif event_type == "READY":
                self.session_id = payload["d"].get("session_id")
                print(f"Ready! Session: {self.session_id}")
            elif event_type == "RESUMED":
                print("Session resumed successfully.")
        elif op == 10:  # Hello
            self.heartbeat_interval = payload["d"]["heartbeat_interval"]
            await self._identify()
            asyncio.create_task(self._heartbeat_loop())
        elif op == 11:  # Heartbeat ACK
            print("Heartbeat ACK received.")
        elif op == 7:  # Reconnect
            print("Server requested reconnect.")
            await self.ws.close()
        elif op == 9:  # Invalid Session
            print("Invalid session, clearing session data.")
            self.session_id = None
            self.last_seq = None

    async def _identify(self):
        """Sends the IDENTIFY payload to authenticate the session."""
        payload = {
            "op": 2,
            "d": {
                "token": f"QQBot {self.access_token}",
                "intents": (1 << 25) | (1 << 30), # GROUP_AND_C2C | PUBLIC_GUILD_MESSAGES
                "shard": [0, 1],
            }
        }
        await self.ws.send(json.dumps(payload))
        print("Identify payload sent.")

    async def _heartbeat_loop(self):
        """Sends heartbeats periodically to keep the connection alive."""
        while True:
            await asyncio.sleep(self.heartbeat_interval / 1000)
            await self._send_heartbeat()

    async def _send_heartbeat(self):
        """Sends a heartbeat payload."""
        payload = {"op": 1, "d": self.last_seq}
        await self.ws.send(json.dumps(payload))

    async def _handle_user_message(self, data: dict):
        """Processes a user message, gets a response from Manus, and sends it back."""
        user_id = data["author"]["id"]
        content = data["content"].strip()
        msg_id = data["id"]
        
        # Determine the chat type and target ID
        if "channel_id" in data:
            chat_type = "channel"
            target_id = data["channel_id"]
        elif "group_openid" in data:
            chat_type = "group"
            target_id = data["group_openid"]
        else:
            chat_type = "private"
            target_id = data["author"]["user_openid"]

        print(f"Received message from {user_id} in {chat_type} {target_id}: {content}")

        manus_response = await self.manus_client.get_response(user_id, content, data.get("attachments"))
        await self.send_response(target_id, chat_type, manus_response, msg_id)

    def _get_msg_seq(self, msg_id: str = "") -> int:
        """Generates a message sequence number (0-65535)."""
        time_part = int(time.time() * 1000) % 100000000
        rand = random.randint(0, 65535)
        return (time_part ^ rand) % 65536

    async def send_response(self, target_id: str, chat_type: str, response_data: dict, msg_id: str):
        """Sends the structured response from Manus to the user."""
        text = response_data.get("text")
        media = response_data.get("media", [])

        if text:
            payload = {
                "content": text,
                "msg_type": 0,
                "msg_seq": self._get_msg_seq(msg_id),
                "msg_id": msg_id
            }
            await self._send_api_request("POST", chat_type, target_id, payload)

        for item in media:
            await self._send_media(target_id, chat_type, item["type"], item["url"], msg_id, item.get("filename"))

    async def _send_media(self, target_id: str, chat_type: str, media_type: str, url: str, msg_id: str, filename: str = None):
        """Uploads and sends a media file."""
        try:
            file_type_map = {"image": 1, "video": 2, "audio": 3, "file": 4}
            qq_file_type = file_type_map.get(media_type, 4)

            # Download media content
            response = await self.http_client.get(url)
            response.raise_for_status()
            file_data = base64.b64encode(response.content).decode("utf-8")

            # Get file_info from QQ API
            upload_payload = {
                "file_type": qq_file_type,
                "file_data": file_data,
                "srv_send_msg": False
            }
            # Add filename for file type uploads
            if qq_file_type == 4 and filename:
                upload_payload["file_name"] = filename

            upload_endpoint = f"/v2/users/{target_id}/files" if chat_type == "private" else f"/v2/groups/{target_id}/files"
            upload_resp = await self._send_api_request("POST", chat_type, target_id, upload_payload, endpoint=upload_endpoint)

            if not upload_resp or "file_info" not in upload_resp:
                raise Exception("Failed to get file_info from QQ API")

            # Send media message
            media_payload = {
                "msg_type": 7,
                "media": {"file_info": upload_resp["file_info"]},
                "msg_seq": self._get_msg_seq(msg_id),
                "msg_id": msg_id
            }
            await self._send_api_request("POST", chat_type, target_id, media_payload)

        except Exception as e:
            print(f"Failed to send media: {e}")
            error_payload = {
                "content": f"[Failed to send {media_type}]",
                "msg_type": 0,
                "msg_seq": self._get_msg_seq(msg_id),
                "msg_id": msg_id
            }
            await self._send_api_request("POST", chat_type, target_id, error_payload)

    async def _send_api_request(self, method: str, chat_type: str, target_id: str, payload: dict, endpoint: str = None) -> dict:
        """A generic helper to send requests to the QQ Bot API."""
        await self._refresh_access_token()
        headers = {
            "Authorization": f"QQBot {self.access_token}",
            "Content-Type": "application/json"
        }

        if not endpoint:
            if chat_type == "private":
                endpoint = f"/v2/users/{target_id}/messages"
            elif chat_type == "group":
                endpoint = f"/v2/groups/{target_id}/messages"
            else: # channel
                endpoint = f"/channels/{target_id}/messages"

        url = f"{API_BASE_URL}{endpoint}"

        try:
            response = await self.http_client.request(method, url, headers=headers, json=payload)
            response.raise_for_status()
            print(f"API request to {url} successful.")
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"API Error sending to {url}: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            print(f"Error sending API request to {url}: {e}")
        return None
