'''Configuration loader for the application.'''

import os
from dotenv import load_dotenv

load_dotenv()

QQBOT_APP_ID = os.environ.get("QQBOT_APP_ID")
QQBOT_APP_SECRET = os.environ.get("QQBOT_APP_SECRET")
MANUS_API_KEY = os.environ.get("MANUS_API_KEY")

API_BASE_URL = "https://api.sgroup.qq.com"
TOKEN_URL = "https://bots.qq.com/app/getAppAccessToken"
