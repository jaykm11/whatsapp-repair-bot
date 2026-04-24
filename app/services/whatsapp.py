"""
WhatsApp Cloud API Service
Handles media downloads and message sending via Meta's WhatsApp API
"""

import logging
import httpx
from app.config import settings

logger = logging.getLogger(__name__)


class WhatsAppService:
    """Service for interacting with Meta WhatsApp Cloud API"""

    def __init__(self):
        self.base_url = f"https://graph.facebook.com/{settings.whatsapp_api_version}"
        self.headers = {
            "Authorization": f"Bearer {settings.whatsapp_token}",
            "Content-Type": "application/json"
        }

    async def download_media(self, media_id: str) -> bytes:
        """
        Download media file from WhatsApp servers using media ID

        Args:
            media_id: The media ID from WhatsApp message

        Returns:
            Media file content as bytes

        Raises:
            httpx.HTTPError: If download fails
        """
        try:
            # Step 1: Get media URL from media ID
            async with httpx.AsyncClient() as client:
                logger.info(f"Fetching media URL for media_id: {media_id}")
                media_url_response = await client.get(
                    f"{self.base_url}/{media_id}",
                    headers=self.headers,
                    timeout=30.0
                )
                media_url_response.raise_for_status()
                media_data = media_url_response.json()
                media_url = media_data.get("url")

                if not media_url:
                    raise ValueError("No URL found in media response")

                # Step 2: Download the actual media file
                logger.info(f"Downloading media from URL: {media_url}")
                media_response = await client.get(
                    media_url,
                    headers={"Authorization": f"Bearer {settings.whatsapp_token}"},
                    timeout=60.0
                )
                media_response.raise_for_status()

                logger.info(f"Media downloaded successfully: {len(media_response.content)} bytes")
                return media_response.content

        except httpx.HTTPError as e:
            logger.error(f"Error downloading media {media_id}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error downloading media: {e}")
            raise

    async def send_text_message(self, to: str, message: str) -> dict:
        """
        Send a text message to a WhatsApp user

        Args:
            to: Recipient phone number (with country code)
            message: Text message to send

        Returns:
            API response as dict

        Raises:
            httpx.HTTPError: If sending fails
        """
        try:
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": to,
                "type": "text",
                "text": {
                    "preview_url": False,
                    "body": message
                }
            }

            async with httpx.AsyncClient() as client:
                logger.info(f"Sending text message to {to}")
                response = await client.post(
                    f"{self.base_url}/{settings.phone_number_id}/messages",
                    headers=self.headers,
                    json=payload,
                    timeout=30.0
                )
                response.raise_for_status()
                result = response.json()
                logger.info(f"Message sent successfully: {result}")
                return result

        except httpx.HTTPError as e:
            logger.error(f"Error sending message to {to}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error sending message: {e}")
            raise

    async def mark_message_read(self, message_id: str) -> dict:
        """
        Mark a message as read

        Args:
            message_id: The WhatsApp message ID

        Returns:
            API response as dict
        """
        try:
            payload = {
                "messaging_product": "whatsapp",
                "status": "read",
                "message_id": message_id
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/{settings.phone_number_id}/messages",
                    headers=self.headers,
                    json=payload,
                    timeout=30.0
                )
                response.raise_for_status()
                return response.json()

        except httpx.HTTPError as e:
            logger.error(f"Error marking message {message_id} as read: {e}")
            raise


# Global service instance
whatsapp_service = WhatsAppService()
