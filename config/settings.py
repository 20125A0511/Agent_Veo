"""Configuration management for the AI Video Agent."""

import os
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings(BaseSettings):
    """Application settings."""
    
    # Gemini API
    gemini_api_key: str = Field(..., env="GEMINI_API_KEY")
    
    # Twitter/X API
    twitter_api_key: Optional[str] = Field(None, env="TWITTER_API_KEY")
    twitter_api_secret: Optional[str] = Field(None, env="TWITTER_API_SECRET")
    twitter_access_token: Optional[str] = Field(None, env="TWITTER_ACCESS_TOKEN")
    twitter_access_token_secret: Optional[str] = Field(None, env="TWITTER_ACCESS_TOKEN_SECRET")
    
    # Instagram
    instagram_username: Optional[str] = Field(None, env="INSTAGRAM_USERNAME")
    instagram_password: Optional[str] = Field(None, env="INSTAGRAM_PASSWORD")
    
    # Facebook
    facebook_page_id: Optional[str] = Field(None, env="FACEBOOK_PAGE_ID")
    facebook_access_token: Optional[str] = Field(None, env="FACEBOOK_ACCESS_TOKEN")
    
    # Video settings
    video_max_duration: int = Field(30, env="VIDEO_MAX_DURATION")
    video_resolution: str = Field("1920x1080", env="VIDEO_RESOLUTION")
    video_fps: int = Field(30, env="VIDEO_FPS")
    
    # Optional webhook
    webhook_url: Optional[str] = Field(None, env="WEBHOOK_URL")
    
    # Paths
    temp_dir: str = Field("./temp", env="TEMP_DIR")
    output_dir: str = Field("./output", env="OUTPUT_DIR")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Create settings instance
settings = Settings()

# Create necessary directories
os.makedirs(settings.temp_dir, exist_ok=True)
os.makedirs(settings.output_dir, exist_ok=True)
