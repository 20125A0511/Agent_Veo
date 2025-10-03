"""Video utility functions."""

import os
from pathlib import Path
from typing import Optional, Dict, Any
import moviepy.editor as mp
from PIL import Image
from loguru import logger


def extract_video_thumbnail(
    video_path: str,
    output_path: Optional[str] = None,
    timestamp: float = 1.0
) -> Optional[str]:
    """
    Extract a thumbnail from a video at a specific timestamp.
    
    Args:
        video_path: Path to the video file
        output_path: Optional output path for thumbnail
        timestamp: Time in seconds to extract frame
        
    Returns:
        Path to thumbnail if successful, None otherwise
    """
    try:
        if not os.path.exists(video_path):
            logger.error(f"Video file not found: {video_path}")
            return None
        
        # Load video
        video = mp.VideoFileClip(video_path)
        
        # Ensure timestamp is within video duration
        timestamp = min(timestamp, video.duration - 0.1)
        
        # Extract frame
        frame = video.get_frame(timestamp)
        
        # Convert to PIL Image
        image = Image.fromarray(frame)
        
        # Determine output path
        if output_path is None:
            video_dir = Path(video_path).parent
            video_name = Path(video_path).stem
            output_path = str(video_dir / f"{video_name}_thumbnail.jpg")
        
        # Save thumbnail
        image.save(output_path, "JPEG", quality=95)
        
        # Cleanup
        video.close()
        
        logger.info(f"Thumbnail extracted: {output_path}")
        return output_path
        
    except Exception as e:
        logger.error(f"Failed to extract thumbnail: {e}")
        return None


def validate_video_file(video_path: str, max_size_mb: int = 100) -> Dict[str, Any]:
    """
    Validate a video file for social media posting.
    
    Args:
        video_path: Path to the video file
        max_size_mb: Maximum file size in MB
        
    Returns:
        Dict containing validation results
    """
    result = {
        "valid": True,
        "errors": [],
        "warnings": [],
        "info": {}
    }
    
    try:
        if not os.path.exists(video_path):
            result["valid"] = False
            result["errors"].append("Video file not found")
            return result
        
        # Check file size
        file_size_mb = os.path.getsize(video_path) / (1024 * 1024)
        result["info"]["size_mb"] = round(file_size_mb, 2)
        
        if file_size_mb > max_size_mb:
            result["valid"] = False
            result["errors"].append(f"File size ({file_size_mb:.1f}MB) exceeds limit ({max_size_mb}MB)")
        
        # Load video to check properties
        try:
            video = mp.VideoFileClip(video_path)
            
            result["info"]["duration"] = round(video.duration, 2)
            result["info"]["fps"] = video.fps
            result["info"]["resolution"] = f"{video.w}x{video.h}"
            
            # Platform-specific validations
            
            # Twitter: max 2:20 (140 seconds), max 512MB
            if video.duration > 140:
                result["warnings"].append("Video exceeds Twitter's 2:20 duration limit")
            
            # Instagram Feed: max 60 seconds
            if video.duration > 60:
                result["warnings"].append("Video exceeds Instagram Feed's 60-second limit")
            
            # Instagram Reels: max 90 seconds
            if video.duration > 90:
                result["warnings"].append("Video exceeds Instagram Reels' 90-second limit")
            
            # Facebook: max 240 minutes
            if video.duration > 14400:
                result["warnings"].append("Video exceeds Facebook's 240-minute limit")
            
            # Check aspect ratio
            aspect_ratio = video.w / video.h
            result["info"]["aspect_ratio"] = round(aspect_ratio, 2)
            
            if aspect_ratio < 0.5 or aspect_ratio > 2.0:
                result["warnings"].append(f"Unusual aspect ratio ({aspect_ratio:.2f}:1) may not display well")
            
            video.close()
            
        except Exception as e:
            result["errors"].append(f"Failed to read video properties: {e}")
            result["valid"] = False
        
    except Exception as e:
        result["errors"].append(f"Validation error: {e}")
        result["valid"] = False
    
    return result
