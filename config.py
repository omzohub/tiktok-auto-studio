
import os

# Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0").strip() or "0")

# Identité Touchline Studio
BRAND_NAME = "TOUCHLINE STUDIO"

# Format vidéo vertical TikTok
VIDEO_WIDTH = 720
VIDEO_HEIGHT = 1280
VIDEO_FPS = 30
VIDEO_SCENE_DURATION = 3

# Style visuel
VISUAL_STYLE = (
    "3D cartoon game avatar, square blocky head, "
    "simple geometric face, colorful streetwear, "
    "vibrant cinematic lighting, detailed environments"
)
