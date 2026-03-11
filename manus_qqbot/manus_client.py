"""Client for interacting with the Manus API using OpenAI SDK."""

import asyncio
import httpx
import traceback
from typing import Literal, Optional
from openai import AsyncOpenAI, BaseModel
from .session_manager import SessionManager


class FileCreate(BaseModel):
    """Response model for file creation request."""
    id: str
    object: Literal["file"]
    filename: str
    status: str
    upload_url: str
    upload_expires_at: str
    created_at: str


class ManusClient:
    """Client for interacting with the Manus API using OpenAI SDK."""

    def __init__(self, api_key: str, session_manager: SessionManager):
        self.api_key = api_key
        self.session_manager = session_manager
        self.client = AsyncOpenAI(
            base_url="https://api.manus.im/v1",
            api_key="**",  # Placeholder value as per Manus documentation
            default_headers={"API_KEY": api_key},
        )

    async def get_response(self, user_id: str, text: str, attachments: list = None) -> dict:
        """
        Gets a response from the Manus API and returns a structured dictionary
        with 'text' and 'media' keys.
        """
        session = self.session_manager.get_session(user_id)
        previous_response_id = session.get("response_id") if session else None

        # Check if user only sent a file without text
        if attachments and (not text or not text.strip()):
            text = "这是一个文件，稍等我下一个指令指示你如何操作"

        content = [{"type": "input_text", "text": text}]

        if attachments:
            for attachment in attachments:
                try:
                    content_type = attachment.get("content_type", "")
                    file_url = attachment["url"]
                    if "image" in content_type:
                        # For images, use image_url directly (no need to upload)
                        content.append({"type": "input_image", "image_url": file_url})
                    else:
                        # For non-image files, upload to get file_id
                        file_id = await self.upload_file(
                            file_url,
                            attachment.get("filename", "attachment")
                        )
                        if file_id:
                            content.append({"type": "input_file", "file_id": file_id})
                except Exception as e:
                    print(f"Failed to process attachment: {e}")

        try:
            # Build kwargs for responses.create
            kwargs = {
                "input": [{"role": "user", "content": content}],
                "extra_body": {
                    "task_mode": "agent",
                    "agent_profile": "manus-1.6",
                },
            }
            if previous_response_id:
                kwargs["previous_response_id"] = previous_response_id

            response = await self.client.responses.create(**kwargs)

            task_id = response.id
            self.session_manager.update_session(user_id, task_id, response.id)

            # Poll for the result
            while response.status in ["running", "pending"]:
                await asyncio.sleep(3)
                response = await self.client.responses.retrieve(response_id=task_id)

            if response.status == "completed":
                self.session_manager.update_session(user_id, task_id, response.id)
                return self._format_response(response.output)
            else:
                return {"text": f"Task failed with status: {response.status}", "media": []}

        except Exception as e:
            print(f"An error occurred with Manus API: {e}")
            print(f"Error type: {type(e).__name__}")
            traceback.print_exc()
            return {"text": "Sorry, an error occurred while processing your request.", "media": []}

    def _format_response(self, output: list) -> dict:
        """Formats the Manus API response into a structured dictionary."""
        text_parts = []
        media_parts = []
        if not output:
            return {"text": "Sorry, I couldn't generate a response.", "media": []}

        # Process the last assistant message
        for msg in reversed(output):
            if msg.role == "assistant" and msg.content:
                for content_item in msg.content:
                    if hasattr(content_item, 'text') and content_item.text:
                        text_parts.append(content_item.text)
                    elif hasattr(content_item, 'type') and content_item.type == "output_file":
                        media_type = "file"
                        mime_type = getattr(content_item, 'mimeType', "")
                        if "image" in mime_type:
                            media_type = "image"
                        elif "audio" in mime_type:
                            media_type = "audio"
                        elif "video" in mime_type:
                            media_type = "video"
                        file_url = getattr(content_item, 'fileUrl', None)
                        if file_url:
                            media_parts.append({"type": media_type, "url": file_url})
                break

        return {"text": "\n".join(text_parts), "media": media_parts}

    async def upload_file(self, file_url: str, filename: str) -> Optional[str]:
        """
        Uploads a file to Manus and returns the file ID.
        Uses the two-step upload process as per Manus API documentation.
        """
        print(f"[upload_file] Starting upload for: {filename}")
        print(f"[upload_file] Source URL: {file_url}")

        try:
            # Step 1: Download the file from the source URL
            print(f"[upload_file] Step 1: Downloading file from source URL...")
            async with httpx.AsyncClient() as client:
                file_response = await client.get(file_url)
            file_response.raise_for_status()
            file_content = file_response.content
            print(f"[upload_file] File downloaded successfully, size: {len(file_content)} bytes")

            # Step 2: Create a file record on Manus to get upload URL
            print(f"[upload_file] Step 2: Creating file record on Manus...")
            print(f"[upload_file] FileCreate model base classes: {FileCreate.__bases__}")

            try:
                file_record = await self.client.post(
                    "/files",
                    body={"filename": filename},
                    cast_to=FileCreate,
                )
                print(f"[upload_file] File record created successfully: {file_record}")
                print(f"[upload_file] File record ID: {file_record.id}")
                print(f"[upload_file] File record status: {file_record.status}")
                print(f"[upload_file] Upload URL: {file_record.upload_url}")
            except Exception as e:
                print(f"[upload_file] ERROR during file record creation: {e}")
                print(f"[upload_file] Error type: {type(e).__name__}")
                traceback.print_exc()
                return None

            # Step 3: Upload file content to the presigned URL
            print(f"[upload_file] Step 3: Uploading file content to presigned URL...")
            async with httpx.AsyncClient() as client:
                upload_response = await client.put(
                    file_record.upload_url,
                    content=file_content
                )
            upload_response.raise_for_status()

            print(f"[upload_file] File uploaded successfully: {file_record.id}")
            return file_record.id

        except httpx.HTTPStatusError as e:
            print(f"[upload_file] HTTP error during file upload: {e.response.status_code} - {e.response.text}")
            traceback.print_exc()
            return None
        except Exception as e:
            print(f"[upload_file] File upload failed for {filename}: {e}")
            print(f"[upload_file] Error type: {type(e).__name__}")
            traceback.print_exc()
            return None
