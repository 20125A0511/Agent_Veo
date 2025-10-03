"""Webhook notification utility."""

import asyncio
import aiohttp
from typing import Dict, Any, Optional
from loguru import logger

from config import settings


async def send_webhook_notification(
    event_type: str,
    data: Dict[str, Any],
    webhook_url: Optional[str] = None
) -> bool:
    """
    Send a webhook notification for events.
    
    Args:
        event_type: Type of event (e.g., "video_generated", "post_published")
        data: Event data to send
        webhook_url: Optional webhook URL (defaults to settings)
        
    Returns:
        True if successful, False otherwise
    """
    url = webhook_url or settings.webhook_url
    
    if not url:
        logger.debug("No webhook URL configured")
        return False
    
    payload = {
        "event": event_type,
        "timestamp": asyncio.get_event_loop().time(),
        "data": data
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    logger.info(f"Webhook notification sent: {event_type}")
                    return True
                else:
                    logger.warning(f"Webhook returned status {response.status}")
                    return False
                    
    except asyncio.TimeoutError:
        logger.error("Webhook notification timed out")
        return False
    except Exception as e:
        logger.error(f"Failed to send webhook notification: {e}")
        return False
