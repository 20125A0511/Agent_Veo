"""Facebook service for posting videos."""

import os
import asyncio
import time
from typing import Optional, Dict, Any
import requests
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from config import settings


class FacebookService:
    """Service for posting videos to Facebook."""
    
    def __init__(self):
        """Initialize Facebook service."""
        self.page_id = settings.facebook_page_id
        self.access_token = settings.facebook_access_token
        self.base_url = "https://graph.facebook.com/v18.0"
        self._validate_config()
    
    def _validate_config(self):
        """Validate Facebook configuration."""
        if not all([self.page_id, self.access_token]):
            logger.warning("Facebook credentials not configured")
    
    def is_configured(self) -> bool:
        """Check if Facebook service is properly configured."""
        return bool(self.page_id and self.access_token)
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def upload_video(self, video_path: str, description: str) -> Optional[str]:
        """
        Upload video to Facebook (resumable upload for large files).
        
        Args:
            video_path: Path to the video file
            description: Video description
            
        Returns:
            Video ID if successful, None otherwise
        """
        if not self.is_configured():
            logger.error("Facebook service not configured")
            return None
        
        if not os.path.exists(video_path):
            logger.error(f"Video file not found: {video_path}")
            return None
        
        try:
            file_size = os.path.getsize(video_path)
            logger.info(f"Starting Facebook video upload: {video_path} ({file_size} bytes)")
            
            # Initialize resumable upload session
            init_url = f"{self.base_url}/{self.page_id}/videos"
            init_params = {
                "access_token": self.access_token,
                "upload_phase": "start",
                "file_size": file_size
            }
            
            init_response = await asyncio.to_thread(
                requests.post,
                init_url,
                params=init_params
            )
            init_response.raise_for_status()
            
            upload_session_id = init_response.json()["upload_session_id"]
            logger.info(f"Upload session created: {upload_session_id}")
            
            # Upload video chunks
            chunk_size = 4 * 1024 * 1024  # 4MB chunks
            with open(video_path, 'rb') as video_file:
                chunk_num = 0
                while True:
                    chunk = video_file.read(chunk_size)
                    if not chunk:
                        break
                    
                    start_offset = chunk_num * chunk_size
                    
                    upload_params = {
                        "access_token": self.access_token,
                        "upload_phase": "transfer",
                        "upload_session_id": upload_session_id,
                        "start_offset": start_offset
                    }
                    
                    files = {
                        "video_file_chunk": (os.path.basename(video_path), chunk, "video/mp4")
                    }
                    
                    upload_response = await asyncio.to_thread(
                        requests.post,
                        init_url,
                        params=upload_params,
                        files=files
                    )
                    upload_response.raise_for_status()
                    
                    chunk_num += 1
                    logger.debug(f"Uploaded chunk {chunk_num} ({start_offset} bytes)")
            
            # Finish upload
            finish_params = {
                "access_token": self.access_token,
                "upload_phase": "finish",
                "upload_session_id": upload_session_id,
                "description": description
            }
            
            finish_response = await asyncio.to_thread(
                requests.post,
                init_url,
                params=finish_params
            )
            finish_response.raise_for_status()
            
            result = finish_response.json()
            if result.get("success"):
                video_id = upload_session_id
                logger.success(f"Video uploaded successfully: {video_id}")
                return video_id
            else:
                logger.error(f"Upload failed: {result}")
                return None
            
        except Exception as e:
            logger.error(f"Failed to upload video to Facebook: {e}")
            raise
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def post_video(
        self,
        video_path: str,
        caption: str,
        hashtags: Optional[list] = None,
        schedule_time: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Post a video to Facebook page.
        
        Args:
            video_path: Path to the video file
            caption: Post caption
            hashtags: Optional list of hashtags
            schedule_time: Optional Unix timestamp to schedule post
            
        Returns:
            Dict containing post information
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "Facebook service not configured",
                "platform": "facebook"
            }
        
        try:
            # Prepare caption with hashtags
            full_caption = caption
            if hashtags:
                hashtag_text = " ".join([f"#{tag}" for tag in hashtags])
                full_caption = f"{caption}\n\n{hashtag_text}"
            
            # For smaller videos, use direct upload
            file_size = os.path.getsize(video_path)
            if file_size < 100 * 1024 * 1024:  # Less than 100MB
                # Direct upload
                url = f"{self.base_url}/{self.page_id}/videos"
                
                with open(video_path, 'rb') as video_file:
                    files = {
                        'source': (os.path.basename(video_path), video_file, 'video/mp4')
                    }
                    
                    data = {
                        'access_token': self.access_token,
                        'description': full_caption
                    }
                    
                    if schedule_time:
                        data['scheduled_publish_time'] = schedule_time
                        data['published'] = 'false'
                    
                    response = await asyncio.to_thread(
                        requests.post,
                        url,
                        files=files,
                        data=data
                    )
                    response.raise_for_status()
                    
                    result = response.json()
                    post_id = result.get('id')
            else:
                # Use resumable upload for large files
                video_id = await self.upload_video(video_path, full_caption)
                if not video_id:
                    raise Exception("Failed to upload video")
                
                # Wait for processing
                await asyncio.sleep(5)
                post_id = video_id
            
            # Get post URL
            post_url = f"https://www.facebook.com/{self.page_id}/videos/{post_id}"
            
            logger.success(f"Posted to Facebook: {post_url}")
            
            return {
                "success": True,
                "platform": "facebook",
                "post_id": post_id,
                "post_url": post_url,
                "caption": full_caption,
                "scheduled": schedule_time is not None
            }
            
        except Exception as e:
            logger.error(f"Failed to post to Facebook: {e}")
            return {
                "success": False,
                "error": str(e),
                "platform": "facebook"
            }
    
    async def delete_post(self, post_id: str) -> bool:
        """
        Delete a post from Facebook.
        
        Args:
            post_id: ID of the post to delete
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_configured():
            return False
        
        try:
            url = f"{self.base_url}/{post_id}"
            params = {"access_token": self.access_token}
            
            response = await asyncio.to_thread(
                requests.delete,
                url,
                params=params
            )
            response.raise_for_status()
            
            logger.info(f"Deleted Facebook post: {post_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete Facebook post: {e}")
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
            return {"error": "Facebook service not configured"}
        
        try:
            # Get post insights
            url = f"{self.base_url}/{post_id}/insights"
            params = {
                "access_token": self.access_token,
                "metric": "post_video_views,post_video_view_time,post_reactions_by_type_total,post_comments,post_shares"
            }
            
            response = await asyncio.to_thread(
                requests.get,
                url,
                params=params
            )
            response.raise_for_status()
            
            insights_data = response.json().get("data", [])
            
            # Parse insights
            metrics = {
                "post_id": post_id,
                "platform": "facebook",
                "views": 0,
                "watch_time": 0,
                "likes": 0,
                "comments": 0,
                "shares": 0
            }
            
            for insight in insights_data:
                name = insight.get("name")
                values = insight.get("values", [])
                if values:
                    value = values[0].get("value", 0)
                    
                    if name == "post_video_views":
                        metrics["views"] = value
                    elif name == "post_video_view_time":
                        metrics["watch_time"] = value
                    elif name == "post_reactions_by_type_total":
                        metrics["likes"] = sum(value.values()) if isinstance(value, dict) else value
                    elif name == "post_comments":
                        metrics["comments"] = value
                    elif name == "post_shares":
                        metrics["shares"] = value
            
            # Get basic post info
            post_url = f"{self.base_url}/{post_id}"
            post_params = {
                "access_token": self.access_token,
                "fields": "created_time"
            }
            
            post_response = await asyncio.to_thread(
                requests.get,
                post_url,
                params=post_params
            )
            if post_response.ok:
                post_data = post_response.json()
                metrics["created_at"] = post_data.get("created_time")
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to get Facebook metrics: {e}")
            return {"error": str(e)}


# Singleton instance
facebook_service = FacebookService()
