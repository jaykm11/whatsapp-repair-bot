"""
Pydantic models for WhatsApp webhook payloads
Based on Meta WhatsApp Cloud API message structure
"""

from typing import Optional, List, Any
from pydantic import BaseModel, Field


class Profile(BaseModel):
    """User profile information"""
    name: str


class TextMessage(BaseModel):
    """Text message content"""
    body: str


class MediaMessage(BaseModel):
    """Media (image/video) message content"""
    id: str = Field(..., description="Media ID for downloading")
    mime_type: Optional[str] = None
    sha256: Optional[str] = None


class MessageContent(BaseModel):
    """Message content - can be text, image, or video"""
    from_: str = Field(..., alias="from", description="Sender phone number")
    id: str = Field(..., description="Message ID")
    timestamp: str
    type: str = Field(..., description="Message type: text, image, video, etc.")

    # Optional fields based on message type
    text: Optional[TextMessage] = None
    image: Optional[MediaMessage] = None
    video: Optional[MediaMessage] = None


class MessageMetadata(BaseModel):
    """Metadata about the message"""
    display_phone_number: str
    phone_number_id: str


class MessageValue(BaseModel):
    """Value object containing messages and metadata"""
    messaging_product: str
    metadata: MessageMetadata
    contacts: Optional[List[dict]] = None
    messages: Optional[List[MessageContent]] = None
    statuses: Optional[List[dict]] = None  # For message status updates


class MessageChange(BaseModel):
    """Change object from webhook"""
    value: MessageValue
    field: str


class MessageEntry(BaseModel):
    """Entry in the webhook payload"""
    id: str
    changes: List[MessageChange]


class WebhookEvent(BaseModel):
    """Root webhook event structure"""
    object: str = Field(..., description="Should be 'whatsapp_business_account'")
    entry: List[MessageEntry]


class WebhookVerification(BaseModel):
    """Webhook verification request from Meta"""
    mode: str = Field(..., alias="hub.mode")
    challenge: str = Field(..., alias="hub.challenge")
    verify_token: str = Field(..., alias="hub.verify_token")

    class Config:
        populate_by_name = True
