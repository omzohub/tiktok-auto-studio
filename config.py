import os

# Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0").strip() or "0")

# Identité
BRAND_NAME = "TOUCHLINE STUDIO"
BOT_NAME = "Touchline AI"

# Vidéo verticale
VIDEO_WIDTH = 720
VIDEO_HEIGHT = 1280
VIDEO_FPS = 30
VIDEO_SCENE_DURATION = 4
VIDEO_FORMAT = "mp4"

# Style visuel par défaut
VISUAL_STYLE = (
    "Cinematic 3D animation, colorful detailed environments, "
    "expressive characters, realistic lighting, smooth animation, "
    "high quality composition"
)

# Styles disponibles dans le panel
VISUAL_STYLES = {
    "cinematic": "Cinématique",
    "3d": "Animation 3D",
    "realistic": "Réaliste",
    "cartoon": "Cartoon",
    "anime": "Anime",
    "documentary": "Documentaire",
    "minimal": "Minimaliste"
}

# Voix française
VOICE = "fr-FR-HenriNeural"
VOICE_RATE = "+0%"
VOICE_VOLUME = "+0%"

# Sous-titres
SUBTITLE_FONT = "Arial"
SUBTITLE_SIZE = 18
SUBTITLE_COLOR = "&H00FFFFFF"
SUBTITLE_OUTLINE = "&H00000000"

# Dossiers
DATA_DIR = "data"
OUTPUT_DIR = "data/videos"
REFERENCE_DIR = "data/references"
QUEUE_FILE = "data/queue.json"

# API — uniquement via GitHub Secrets
CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
CLOUDFLARE_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()

# Sécurité
def is_admin(chat_id):
    return ADMIN_CHAT_ID != 0 and str(chat_id) == str(ADMIN_CHAT_ID)