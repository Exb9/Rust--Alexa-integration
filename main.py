import os
import time
import logging
import requests
import asyncio
from rustplus import RustSocket, EntityEvent, ServerDetails
from rustplus.exceptions import RequestError
from rustplus.remote.rustplus_proto import AppFlag

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Environment Variables
STEAM_ID = int(os.getenv("STEAM_ID", 0))
RUST_TOKEN = int(os.getenv("RUST_TOKEN", 0))
RUST_SERVER_IP = os.getenv("RUST_SERVER_IP", "")
RUST_PORT = os.getenv("RUST_PORT", "28015")
ALARM_ENTITY_ID = int(os.getenv("ALARM_ENTITY_ID", 0))
ALEXA_WEBHOOK_URL = os.getenv("ALEXA_WEBHOOK_URL", "")

# Validate Env Vars
if not all([STEAM_ID, RUST_TOKEN, RUST_SERVER_IP, ALARM_ENTITY_ID, ALEXA_WEBHOOK_URL]):
    logger.error("Missing required environment variables. Please check .env file.")
    exit(1)

class RustBridge:
    def __init__(self):
        self.server_details = ServerDetails(
            RUST_SERVER_IP,
            RUST_PORT,
            STEAM_ID,
            RUST_TOKEN
        )
        self.socket = RustSocket(self.server_details)
        self.last_triggered = 0
        self.cooldown = 60  # Seconds

    async def connect(self):
        """Connect to the Rust+ Server"""
        try:
            await self.socket.connect()
            logger.info(f"Connected to Rust+ Server at {RUST_SERVER_IP}:{RUST_PORT}")
            
            # Explicitly subscribe to the entity to ensure we receive updates
            # using a custom safe method to handle 'too_many_subscribers' without crashing
            await self.safe_subscribe(ALARM_ENTITY_ID)

        except Exception as e:
            logger.error(f"Failed to connect to Rust+: {e}")
            # We will let the main loop handle reconnection retry

    async def safe_subscribe(self, eid):
        """
        Manually construct subscription packet and wait for response to handle errors gracefully.
        This avoids the background task crash when 'too_many_subscribers' error is returned.
        """
        try:
            # Generate request using internal method to handle seq and ratelimiting
            packet = await self.socket._generate_request()
            
            flag = AppFlag()
            flag.value = True
            packet.set_subscription = flag
            packet.entity_id = eid
            
            # Use send_and_get to wait for response. 
            # This registers a listener for the response seq, so handle_message won't raise exception.
            response = await self.socket.ws.send_and_get(packet)
            
            # Check for error in response
            if response and response.response.error.error:
                 error_msg = response.response.error.error
                 if "too_many_subscribers" in error_msg:
                     logger.warning(f"Subscription warning: {error_msg} (Monitoring should still work if already subscribed)")
                 else:
                     logger.error(f"Subscription failed: {error_msg}")
            else:
                 logger.info(f"Subscribed to Smart Alarm Entity ID: {eid}")
                 
        except Exception as e:
            logger.error(f"Error during safe_subscribe: {e}")
            # We will let the main loop handle reconnection retry

    def trigger_webhook(self):
        """Send the Webhook to Alexa"""
        try:
            logger.info("Alarm detected! Firing Webhook...")
            response = requests.get(ALEXA_WEBHOOK_URL, timeout=10)
            if response.status_code == 200:
                logger.info("Webhook sent successfully.")
            else:
                logger.warning(f"Webhook failed with status code: {response.status_code}")
        except Exception as e:
            logger.error(f"Error sending webhook: {e}")

    async def alert_callback(self, event: EntityEvent):
        """Callback triggered when the Smart Alarm state changes"""
        # Event value is usually 'true' or 'false' (boolean or string representation depending on library version)
        # Inspecting the event object is safer.
        
        logger.info(f"Received event: {event}")
        
        # Check if the event value indicates activity
        # event.value can be 'True'/'False' string or boolean depending on library version logic
        is_active = str(event.value).lower() == 'true'
        
        if is_active:
            current_time = time.time()
            if current_time - self.last_triggered > self.cooldown:
                self.trigger_webhook()
                self.last_triggered = current_time
            else:
                logger.info("Alarm active, but cooldown is in effect.")
        # else:
            # logger.info("Alarm deactivated.")

    async def run(self):
        """Main loop to keep connection alive"""
        
        # Register the listener
        # The library uses a decorator with ServerDetails and EntityID
        @EntityEvent(self.server_details, ALARM_ENTITY_ID)
        async def handle_entity_event(event):
            await self.alert_callback(event)

        while True:
            try:
                # Check if connected (accessing underlying websocket connection)
                if self.socket.ws.connection is None:
                     logger.info("Connecting to Rust+...")
                     await self.connect()
                
                # Polling Fallback: Check entity state periodically
                # This ensures we work even if subscription failed (too_many_subscribers)
                if self.socket.ws.connection is not None:
                    try:
                        info = await self.socket.get_entity_info(ALARM_ENTITY_ID)
                        if info and not getattr(info, "error", None):
                            # info.value is usually the state for switches/alarms
                            # We need to check if it's active
                            # Note: RustEntityInfo structure might vary, but usually has 'value' boolean
                            is_active = getattr(info, "value", False)
                            
                            # Log state for debugging (optional, can be noisy)
                            # logger.debug(f"Entity State: {is_active}")
                            
                            if is_active:
                                current_time = time.time()
                                if current_time - self.last_triggered > self.cooldown:
                                    logger.info(f"Alarm detected via polling! Value: {is_active}")
                                    self.trigger_webhook()
                                    self.last_triggered = current_time
                    except Exception as e:
                        logger.error(f"Polling error: {e}")

                # Poll every 5 seconds (fast enough for alarm, respecting rate limits)
                await asyncio.sleep(5)

            except Exception as e:
                logger.error(f"Connection error: {e}")
                logger.info("Reconnecting in 5 seconds...")
                await asyncio.sleep(5)
                # Cleanup and retry
                try:
                    await self.socket.disconnect()
                except:
                    pass

if __name__ == "__main__":
    bridge = RustBridge()
    
    loop = asyncio.get_event_loop()
    loop.run_until_complete(bridge.run())
