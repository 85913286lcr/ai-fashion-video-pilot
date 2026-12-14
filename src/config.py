"""Settings. The API key is read from the environment / a local .env file (never committed)."""
import os

from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("ARK_API_KEY")
BASE_URL = "https://ark.ap-southeast.bytepluses.com/api/v3"

LLM_MODEL = "dola-seed-2-1-turbo-260628"                 # vision QC
IMAGE_MODEL = "seedream-5-0-lite-260128"                 # street plates
VIDEO_MODEL_FAST = "dreamina-seedance-2-5-flash-261115"  # exploration (480p / 720p)
VIDEO_MODEL_PRO = "dreamina-seedance-2-5-260628"         # final render (1080p)
