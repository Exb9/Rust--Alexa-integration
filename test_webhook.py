import os
import requests
import logging

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ManualTest")

# Load environment variables (naive load if python-dotenv not used, checking os.environ)
# Assuming .env is loaded by the shell or docker, but for manual run locally we might need python-dotenv
# For simplicity, we'll try to read .env file manually if vars are missing
def load_env_file():
    if os.path.exists(".env"):
        with open(".env", "r") as f:
            for line in f:
                if "=" in line and not line.startswith("#"):
                    key, val = line.strip().split("=", 1)
                    os.environ[key] = val

load_env_file()

ALEXA_WEBHOOK_URL = os.getenv("ALEXA_WEBHOOK_URL", "")

def trigger_webhook():
    if not ALEXA_WEBHOOK_URL:
        logger.error("ALEXA_WEBHOOK_URL is not set in environment or .env file.")
        return

    logger.info(f"Triggering Webhook URL: {ALEXA_WEBHOOK_URL}")
    try:
        response = requests.get(ALEXA_WEBHOOK_URL, timeout=10)
        logger.info(f"Response Status: {response.status_code}")
        logger.info(f"Response Body: {response.text}")
        if response.status_code == 200:
            logger.info("✅ SUCCESS: Webhook triggered successfully.")
        else:
            logger.error("❌ FAILED: Webhook returned non-200 status.")
    except Exception as e:
        logger.error(f"❌ ERROR: Failed to send request: {e}")

if __name__ == "__main__":
    print("--- Manual Webhook Trigger Test ---")
    trigger_webhook()
