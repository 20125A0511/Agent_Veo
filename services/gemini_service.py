"""Gemini Veo video generation service."""

import os
import asyncio
import time
from typing import Optional, Dict, Any
from pathlib import Path
from google import genai
from google.genai import types
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from config import settings


class GeminiVideoService:
    """Service for generating videos using Google's Gemini Veo."""
    
    def __init__(self):
        """Initialize the Gemini service."""
        self.api_key = settings.gemini_api_key
        self.client = None
        self._init_client()
    
    def _init_client(self):
        """Initialize the Gemini client."""
        try:
            # Initialize the Google GenAI client
            self.client = genai.Client(api_key=self.api_key)
            logger.info("Gemini Veo service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            raise
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def generate_video(self, prompt: str, duration: Optional[int] = None) -> Dict[str, Any]:
        """
        Generate a video from a text prompt using Gemini Veo.
        
        Args:
            prompt: Text description of the video to generate
            duration: Video duration in seconds (default from settings)
            
        Returns:
            Dict containing video metadata and file path
        """
        duration = duration or settings.video_max_duration
        
        logger.info(f"Generating video with prompt: {prompt[:100]}...")
        
        try:
            # Check if we have a valid API key
            if not self.api_key or self.api_key == "placeholder_key_for_testing":
                logger.warning("Using placeholder video generation - no valid Gemini API key")
                return await self._generate_placeholder_video(prompt, duration)
            
            # Use Gemini Veo API for video generation
            logger.info("Using Gemini Veo API for video generation")
            
            # Call the Gemini Veo video generation API
            operation = await asyncio.to_thread(
                self.client.models.generate_videos,
                model="veo-3.0-generate-001",
                prompt=prompt,
            )
            
            # Poll the operation status until the video is ready
            logger.info("Video generation operation started, waiting for completion...")
            while not operation.done:
                logger.debug("Waiting for video generation to complete...")
                await asyncio.sleep(10)
                operation = await asyncio.to_thread(
                    self.client.operations.get,
                    operation
                )
            
            # Get the generated video
            generated_video = operation.response.generated_videos[0]
            
            # Download the video
            video_id = f"video_{int(time.time())}"
            video_filename = f"{video_id}.mp4"
            video_path = Path(settings.output_dir) / video_filename
            
            # Download the video file
            await asyncio.to_thread(
                self.client.files.download,
                file=generated_video.video
            )
            
            # Save the video to our output directory
            await asyncio.to_thread(
                generated_video.video.save,
                str(video_path)
            )
            
            result_data = {
                "video_id": video_id,
                "prompt": prompt,
                "duration": duration,
                "resolution": settings.video_resolution,
                "fps": settings.video_fps,
                "file_path": str(video_path),
                "video_url": None,  # Local file
                "status": "completed",
                "operation_name": operation.name if hasattr(operation, 'name') else None
            }
            
            logger.success(f"Video generation completed: {video_id}")
            return result_data
            
        except Exception as e:
            logger.error(f"Video generation failed: {e}")
            # Fallback to placeholder if API fails
            logger.info("Falling back to placeholder video generation")
            return await self._generate_placeholder_video(prompt, duration)
    
    async def _generate_placeholder_video(self, prompt: str, duration: int) -> Dict[str, Any]:
        """Generate a placeholder video when API is not available."""
        try:
            # Create a simple script without API calls
            script = f"""Video Script for: {prompt}
            
Duration: {duration} seconds
Resolution: {settings.video_resolution}
FPS: {settings.video_fps}

Scene Breakdown:
1. Opening shot: Wide establishing view
2. Main action: Focus on key elements from prompt
3. Closing shot: Satisfying conclusion

Camera Movements:
- Smooth panning shots
- Gradual zoom in/out
- Steady tracking

Visual Elements:
- High contrast lighting
- Vibrant colors
- Clear composition

Note: This is a placeholder video. When Gemini Veo API becomes available, 
real video generation will replace this placeholder.
            """
            
            # Create placeholder video file
            video_id = f"video_{int(time.time())}"
            video_path = Path(settings.output_dir) / f"{video_id}.mp4"
            video_path.touch()
            
            result = {
                "video_id": video_id,
                "prompt": prompt,
                "duration": duration,
                "resolution": settings.video_resolution,
                "fps": settings.video_fps,
                "file_path": str(video_path),
                "script": script,
                "status": "placeholder",
                "message": "Note: Using placeholder as Gemini Veo API is not yet available"
            }
            
            logger.info(f"Placeholder video created: {video_id}")
            return result
            
        except Exception as e:
            logger.error(f"Placeholder video generation failed: {e}")
            raise
    
    async def _download_video(self, video_url: str, video_id: str) -> str:
        """Download video from URL to local file."""
        import requests
        
        try:
            logger.info(f"Downloading video from: {video_url}")
            response = await asyncio.to_thread(requests.get, video_url, stream=True)
            response.raise_for_status()
            
            video_path = Path(settings.output_dir) / f"{video_id}.mp4"
            
            with open(video_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logger.success(f"Video downloaded to: {video_path}")
            return str(video_path)
            
        except Exception as e:
            logger.error(f"Failed to download video: {e}")
            # Create empty file as fallback
            video_path = Path(settings.output_dir) / f"{video_id}.mp4"
            video_path.touch()
            return str(video_path)
    
    async def check_video_status(self, video_id: str) -> Dict[str, Any]:
        """
        Check the status of a video generation job.
        
        Args:
            video_id: ID of the video generation job
            
        Returns:
            Dict containing status information
        """
        try:
            # Check if we have a valid API key
            if not self.api_key or self.api_key == "placeholder_key_for_testing":
                return {
                    "video_id": video_id,
                    "status": "placeholder",
                    "progress": 100,
                    "message": "Using placeholder mode - no valid API key"
                }
            
            # Query the operation status using the video ID
            operation = await asyncio.to_thread(
                self.client.operations.get,
                name=f"operations/{video_id}"
            )
            
            status = "running"
            progress = 0
            
            if operation.done():
                if operation.error:
                    status = "failed"
                    message = f"Video generation failed: {operation.error}"
                else:
                    status = "completed"
                    progress = 100
                    message = "Video generation completed"
            else:
                progress = 50  # Estimate progress
                message = "Video generation in progress"
            
            return {
                "video_id": video_id,
                "status": status,
                "progress": progress,
                "message": message,
                "operation_name": operation.name if hasattr(operation, 'name') else None
            }
            
        except Exception as e:
            logger.error(f"Failed to check video status: {e}")
            return {
                "video_id": video_id,
                "status": "error",
                "progress": 0,
                "message": f"Error checking status: {e}"
            }
    
    async def get_video_metadata(self, video_path: str) -> Dict[str, Any]:
        """
        Get metadata for a generated video.
        
        Args:
            video_path: Path to the video file
            
        Returns:
            Dict containing video metadata
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video not found: {video_path}")
        
        # In production, extract actual metadata
        return {
            "file_path": video_path,
            "size_bytes": os.path.getsize(video_path),
            "duration": settings.video_max_duration,
            "resolution": settings.video_resolution,
            "fps": settings.video_fps,
            "format": "mp4"
        }


# Singleton instance
gemini_service = GeminiVideoService()
