"""Twitter/X API service for posting videos."""

import os
import asyncio
from typing import Optional, Dict, Any
import tweepy
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from config import settings


class TwitterService:
    """Service for posting videos to Twitter/X."""
    
    def __init__(self):
        """Initialize Twitter service."""
        self.api = None
        self.client = None
        self._init_client()
    
    def _init_client(self):
        """Initialize Twitter API client."""
        try:
            if not all([
                settings.twitter_api_key,
                settings.twitter_api_secret,
                settings.twitter_access_token,
                settings.twitter_access_token_secret
            ]):
                logger.warning("Twitter credentials not configured")
                return
            
            logger.info("Initializing Twitter API client...")
            
            # Initialize v1.1 API (for media upload)
            auth = tweepy.OAuthHandler(
                settings.twitter_api_key,
                settings.twitter_api_secret
            )
            auth.set_access_token(
                settings.twitter_access_token,
                settings.twitter_access_token_secret
            )
            self.api = tweepy.API(auth, wait_on_rate_limit=True)
            
            # Initialize v2 client (for tweeting)
            self.client = tweepy.Client(
                consumer_key=settings.twitter_api_key,
                consumer_secret=settings.twitter_api_secret,
                access_token=settings.twitter_access_token,
                access_token_secret=settings.twitter_access_token_secret,
                wait_on_rate_limit=True
            )
            
            # Verify credentials with better error handling
            try:
                user = self.api.verify_credentials()
                logger.info(f"Twitter service initialized successfully. Authenticated as: @{user.screen_name}")
            except tweepy.Unauthorized as e:
                logger.error(f"Twitter API authentication failed - invalid credentials: {e}")
                raise
            except tweepy.Forbidden as e:
                logger.error(f"Twitter API access forbidden - check app permissions: {e}")
                raise
            except tweepy.BadRequest as e:
                logger.error(f"Twitter API bad request - check API keys format: {e}")
                raise
            except Exception as e:
                logger.error(f"Twitter API verification failed: {e}")
                raise
            
        except Exception as e:
            logger.error(f"Failed to initialize Twitter service: {e}")
            self.api = None
            self.client = None
    
    def is_configured(self) -> bool:
        """Check if Twitter service is properly configured."""
        return self.api is not None and self.client is not None
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def upload_video(self, video_path: str) -> Optional[str]:
        """
        Upload video to Twitter.
        
        Args:
            video_path: Path to the video file
            
        Returns:
            Media ID if successful, None otherwise
        """
        if not self.is_configured():
            logger.error("Twitter service not configured")
            return None
        
        if not os.path.exists(video_path):
            logger.error(f"Video file not found: {video_path}")
            return None
        
        try:
            logger.info(f"Uploading video to Twitter: {video_path}")
            
            # Upload media using chunked upload for videos
            media = await asyncio.to_thread(
                self.api.media_upload,
                filename=video_path,
                media_category='tweet_video'
            )
            
            logger.success(f"Video uploaded successfully. Media ID: {media.media_id}")
            return media.media_id_string
            
        except Exception as e:
            logger.error(f"Failed to upload video to Twitter: {e}")
            raise
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def post_video(
        self,
        video_path: str,
        caption: str,
        hashtags: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Post a video to Twitter/X.
        
        Args:
            video_path: Path to the video file
            caption: Tweet text
            hashtags: Optional list of hashtags
            
        Returns:
            Dict containing post information
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "Twitter service not configured",
                "platform": "twitter"
            }
        
        try:
            # Upload video first
            media_id = await self.upload_video(video_path)
            if not media_id:
                raise Exception("Failed to upload video")
            
            # Prepare tweet text
            tweet_text = caption
            if hashtags:
                hashtag_text = " ".join([f"#{tag}" for tag in hashtags])
                # Ensure tweet doesn't exceed character limit
                available_chars = 280 - len(hashtag_text) - 1
                if len(tweet_text) > available_chars:
                    tweet_text = tweet_text[:available_chars-3] + "..."
                tweet_text = f"{tweet_text} {hashtag_text}"
            
            # Post tweet with video
            response = await asyncio.to_thread(
                self.client.create_tweet,
                text=tweet_text,
                media_ids=[media_id]
            )
            
            tweet_id = response.data['id']
            tweet_url = f"https://twitter.com/i/status/{tweet_id}"
            
            logger.success(f"Posted to Twitter: {tweet_url}")
            
            return {
                "success": True,
                "platform": "twitter",
                "post_id": tweet_id,
                "post_url": tweet_url,
                "caption": tweet_text,
                "media_id": media_id
            }
            
        except Exception as e:
            logger.error(f"Failed to post to Twitter: {e}")
            return {
                "success": False,
                "error": str(e),
                "platform": "twitter"
            }
    
    async def delete_post(self, post_id: str) -> bool:
        """
        Delete a post from Twitter.
        
        Args:
            post_id: ID of the post to delete
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_configured():
            return False
        
        try:
            await asyncio.to_thread(
                self.client.delete_tweet,
                post_id
            )
            logger.info(f"Deleted Twitter post: {post_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete Twitter post: {e}")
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
            return {"error": "Twitter service not configured"}
        
        try:
            tweet = await asyncio.to_thread(
                self.client.get_tweet,
                post_id,
                tweet_fields=['public_metrics', 'created_at']
            )
            
            if tweet.data:
                metrics = tweet.data.public_metrics
                return {
                    "post_id": post_id,
                    "platform": "twitter",
                    "likes": metrics.get('like_count', 0),
                    "retweets": metrics.get('retweet_count', 0),
                    "replies": metrics.get('reply_count', 0),
                    "views": metrics.get('impression_count', 0),
                    "created_at": str(tweet.data.created_at)
                }
            
            return {"error": "Tweet not found"}
            
        except Exception as e:
            logger.error(f"Failed to get Twitter metrics: {e}")
            return {"error": str(e)}


# Singleton instance
twitter_service = TwitterService()
