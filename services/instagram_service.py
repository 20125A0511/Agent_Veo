"""Instagram service for posting videos."""

import os
import asyncio
from typing import Optional, Dict, Any
from instagrapi import Client
from instagrapi.types import StoryMention, StoryLink, StoryHashtag
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential
from pathlib import Path

from config import settings


class InstagramService:
    """Service for posting videos to Instagram."""
    
    def __init__(self):
        """Initialize Instagram service."""
        self.client = None
        self._init_client()
    
    def _init_client(self):
        """Initialize Instagram client."""
        try:
            if not all([settings.instagram_username, settings.instagram_password]):
                logger.warning("Instagram credentials not configured")
                return
            
            self.client = Client()
            
            # Login to Instagram
            self.client.login(
                settings.instagram_username,
                settings.instagram_password
            )
            
            logger.info("Instagram service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Instagram service: {e}")
            self.client = None
    
    def is_configured(self) -> bool:
        """Check if Instagram service is properly configured."""
        return self.client is not None
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def post_video_to_feed(
        self,
        video_path: str,
        caption: str,
        hashtags: Optional[list] = None,
        location: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Post a video to Instagram feed.
        
        Args:
            video_path: Path to the video file
            caption: Post caption
            hashtags: Optional list of hashtags
            location: Optional location name
            
        Returns:
            Dict containing post information
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "Instagram service not configured",
                "platform": "instagram"
            }
        
        try:
            # Prepare caption with hashtags
            full_caption = caption
            if hashtags:
                hashtag_text = " ".join([f"#{tag}" for tag in hashtags])
                full_caption = f"{caption}\n\n{hashtag_text}"
            
            logger.info(f"Posting video to Instagram feed: {video_path}")
            
            # Upload video to feed
            media = await asyncio.to_thread(
                self.client.video_upload,
                Path(video_path),
                full_caption
            )
            
            post_url = f"https://www.instagram.com/p/{media.code}/"
            
            logger.success(f"Posted to Instagram feed: {post_url}")
            
            return {
                "success": True,
                "platform": "instagram",
                "post_type": "feed",
                "post_id": media.pk,
                "post_code": media.code,
                "post_url": post_url,
                "caption": full_caption
            }
            
        except Exception as e:
            logger.error(f"Failed to post to Instagram feed: {e}")
            return {
                "success": False,
                "error": str(e),
                "platform": "instagram"
            }
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def post_video_to_reels(
        self,
        video_path: str,
        caption: str,
        hashtags: Optional[list] = None,
        cover_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Post a video as Instagram Reel.
        
        Args:
            video_path: Path to the video file
            caption: Reel caption
            hashtags: Optional list of hashtags
            cover_path: Optional path to cover image
            
        Returns:
            Dict containing post information
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "Instagram service not configured",
                "platform": "instagram"
            }
        
        try:
            # Prepare caption with hashtags
            full_caption = caption
            if hashtags:
                hashtag_text = " ".join([f"#{tag}" for tag in hashtags])
                full_caption = f"{caption}\n\n{hashtag_text}"
            
            logger.info(f"Posting video to Instagram Reels: {video_path}")
            
            # Upload as Reel
            media = await asyncio.to_thread(
                self.client.clip_upload,
                Path(video_path),
                full_caption,
                thumbnail=Path(cover_path) if cover_path else None
            )
            
            post_url = f"https://www.instagram.com/reel/{media.code}/"
            
            logger.success(f"Posted to Instagram Reels: {post_url}")
            
            return {
                "success": True,
                "platform": "instagram",
                "post_type": "reels",
                "post_id": media.pk,
                "post_code": media.code,
                "post_url": post_url,
                "caption": full_caption
            }
            
        except Exception as e:
            logger.error(f"Failed to post to Instagram Reels: {e}")
            return {
                "success": False,
                "error": str(e),
                "platform": "instagram"
            }
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def post_video_to_story(
        self,
        video_path: str,
        caption: Optional[str] = None,
        hashtags: Optional[list] = None,
        link: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Post a video to Instagram Story.
        
        Args:
            video_path: Path to the video file
            caption: Optional story caption
            hashtags: Optional list of hashtags
            link: Optional link to add to story
            
        Returns:
            Dict containing post information
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "Instagram service not configured",
                "platform": "instagram"
            }
        
        try:
            logger.info(f"Posting video to Instagram Story: {video_path}")
            
            # Prepare story mentions/hashtags
            story_hashtags = []
            if hashtags:
                for tag in hashtags[:10]:  # Instagram limits hashtags in stories
                    story_hashtags.append(
                        StoryHashtag(hashtag=tag, x=0.5, y=0.5)
                    )
            
            # Upload to story
            story = await asyncio.to_thread(
                self.client.video_upload_to_story,
                Path(video_path),
                caption=caption,
                hashtags=story_hashtags,
                links=[StoryLink(webUri=link)] if link else None
            )
            
            logger.success(f"Posted to Instagram Story: {story.pk}")
            
            return {
                "success": True,
                "platform": "instagram",
                "post_type": "story",
                "story_id": story.pk,
                "caption": caption
            }
            
        except Exception as e:
            logger.error(f"Failed to post to Instagram Story: {e}")
            return {
                "success": False,
                "error": str(e),
                "platform": "instagram"
            }
    
    async def delete_post(self, post_id: str) -> bool:
        """
        Delete a post from Instagram.
        
        Args:
            post_id: ID of the post to delete
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_configured():
            return False
        
        try:
            await asyncio.to_thread(
                self.client.media_delete,
                post_id
            )
            logger.info(f"Deleted Instagram post: {post_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete Instagram post: {e}")
            return False
    
    async def get_post_metrics(self, post_id: str) -> Dict[str, Any]:
        """
        Get metrics for a posted video.
        
        Args:
            post_id: ID of the post
            
        Returns:
            Dict containing post metrics
        """
        if not self.is_configured():
            return {"error": "Instagram service not configured"}
        
        try:
            media_info = await asyncio.to_thread(
                self.client.media_info,
                post_id
            )
            
            return {
                "post_id": post_id,
                "platform": "instagram",
                "likes": media_info.like_count,
                "comments": media_info.comment_count,
                "views": media_info.view_count if hasattr(media_info, 'view_count') else 0,
                "saves": media_info.save_count if hasattr(media_info, 'save_count') else 0,
                "shares": media_info.share_count if hasattr(media_info, 'share_count') else 0,
                "created_at": str(media_info.taken_at)
            }
            
        except Exception as e:
            logger.error(f"Failed to get Instagram metrics: {e}")
            return {"error": str(e)}


# Singleton instance
instagram_service = InstagramService()
