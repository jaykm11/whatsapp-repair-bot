"""
Agent Orchestration Layer
Coordinates WhatsApp message handling, media processing, and AI analysis
"""

import logging
from app.models import MessageContent
from app.services.whatsapp import whatsapp_service
from app.services.gemini import gemini_service
from app.services.professional_matcher import (
    get_profession_type,
    recommend_professionals,
    format_professional_recommendations
)

logger = logging.getLogger(__name__)


async def process_message(message: MessageContent, sender: str):
    """
    Main orchestration function for processing incoming WhatsApp messages

    Args:
        message: The WhatsApp message object
        sender: Sender's phone number
    """
    try:
        logger.info(f"Processing message from {sender}, type: {message.type}")

        # Mark message as read (optional but good UX)
        try:
            await whatsapp_service.mark_message_read(message.id)
        except Exception as e:
            logger.warning(f"Could not mark message as read: {e}")

        # Route based on message type
        if message.type == "text":
            await handle_text_message(message, sender)
        elif message.type == "image":
            await handle_image_message(message, sender)
        elif message.type == "video":
            await handle_video_message(message, sender)
        else:
            logger.warning(f"Unsupported message type: {message.type}")
            await send_unsupported_message(sender)

    except Exception as e:
        logger.error(f"Error processing message from {sender}: {e}", exc_info=True)
        await send_error_message(sender)


async def handle_text_message(message: MessageContent, sender: str):
    """Handle incoming text messages"""
    text_body = message.text.body.lower() if message.text else ""

    logger.info(f"Text message from {sender}: {text_body}")

    # Simple command handling
    if text_body in ["help", "start", "hello", "hi"]:
        welcome_message = """👋 Welcome to Houston Home Repair AI!

I can help diagnose household plumbing and HVAC issues.

**How to use:**
📸 Send me a photo of your household issue
💬 Optionally include a description of the problem

I'll analyze the image and provide:
• Simple explanation for you
• Technical brief for our repair team

**Examples:**
"Here's my leaking pipe"
"AC not cooling properly"
"Water heater making noise"

Send a photo to get started! 🔧"""
        await whatsapp_service.send_text_message(sender, welcome_message)
    else:
        # Generic response for text without image
        await whatsapp_service.send_text_message(
            sender,
            "Thanks for your message! To diagnose the issue, please send me a photo of the problem. You can include a description with the photo too. 📸"
        )


async def handle_image_message(message: MessageContent, sender: str):
    """Handle incoming image messages - main use case"""
    try:
        if not message.image:
            logger.error("Image message has no image data")
            await send_error_message(sender)
            return

        # Send acknowledgment
        await whatsapp_service.send_text_message(
            sender,
            "🔍 Analyzing your image... This may take a moment."
        )

        # Download the image
        logger.info(f"Downloading image: {message.image.id}")
        image_bytes = await whatsapp_service.download_media(message.image.id)

        # Get optional text description if provided
        user_description = message.text.body if message.text else ""

        # Analyze with Gemini
        logger.info("Sending image to Gemini for analysis")
        analysis = await gemini_service.analyze_image(image_bytes, user_description)

        # Get professional recommendations based on diagnosis
        profession_type = get_profession_type(analysis['full_response'])
        severity = analysis.get('severity', 'Medium')

        logger.info(f"Issue type: {profession_type}, Severity: {severity}")

        recommendations, urgency_note = recommend_professionals(
            profession_type=profession_type,
            severity=severity,
            max_recommendations=3
        )

        professional_section = format_professional_recommendations(
            recommendations,
            urgency_note
        )

        # Format and send response
        response_message = f"""🏠 **Household Issue Diagnosis**

{analysis['homeowner_brief']}

---

📋 **For Our Repair Team:**

{analysis['pro_brief']}{professional_section}"""

        await whatsapp_service.send_text_message(sender, response_message)
        logger.info(f"Successfully processed image for {sender}")

    except Exception as e:
        logger.error(f"Error handling image message: {e}", exc_info=True)
        await send_error_message(sender)


async def handle_video_message(message: MessageContent, sender: str):
    """Handle incoming video messages"""
    # For now, we'll ask users to send images instead
    # Video analysis could be added later
    await whatsapp_service.send_text_message(
        sender,
        "📹 Video received! For best results, please send a clear photo of the issue instead. I can analyze images more accurately. Thanks! 📸"
    )


async def send_unsupported_message(sender: str):
    """Send message for unsupported content types"""
    await whatsapp_service.send_text_message(
        sender,
        "I can only analyze photos of household issues right now. Please send an image showing the problem! 📸"
    )


async def send_error_message(sender: str):
    """Send error message when something goes wrong"""
    await whatsapp_service.send_text_message(
        sender,
        "⚠️ Sorry, something went wrong while processing your request. Please try again, or contact us directly at (Houston) 555-REPAIR."
    )
