"""Main AI Video Generation Agent."""

import asyncio
import sys
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import click
from loguru import logger
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from config import settings
from services import (
    gemini_service,
    twitter_service,
    instagram_service,
    facebook_service
)
from utils import get_port_with_fallback


console = Console()


class VideoGenerationAgent:
    """Main agent for video generation and social media posting."""
    
    def __init__(self):
        """Initialize the agent."""
        self.gemini = gemini_service
        self.twitter = twitter_service
        self.instagram = instagram_service
        self.facebook = facebook_service
        
        # Configure logging
        logger.remove()
        logger.add(
            sys.stderr,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
        )
        logger.add(
            "logs/agent_{time}.log",
            rotation="1 day",
            retention="7 days",
            level="DEBUG"
        )
    
    async def generate_video(self, prompt: str, duration: Optional[int] = None) -> Dict[str, Any]:
        """
        Generate a video from a text prompt.
        
        Args:
            prompt: Text description for video generation
            duration: Optional video duration in seconds
            
        Returns:
            Dict containing video information
        """
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]Generating video...", total=None)
            
            try:
                result = await self.gemini.generate_video(prompt, duration)
                progress.update(task, completed=True)
                
                console.print("[green]✓[/green] Video generated successfully!")
                return result
                
            except Exception as e:
                progress.update(task, completed=True)
                console.print(f"[red]✗[/red] Video generation failed: {e}")
                raise
    
    async def post_to_platforms(
        self,
        video_path: str,
        caption: str,
        platforms: List[str],
        hashtags: Optional[List[str]] = None
    ) -> Dict[str, Dict[str, Any]]:
        """
        Post video to multiple social media platforms.
        
        Args:
            video_path: Path to the video file
            caption: Post caption
            platforms: List of platforms to post to
            hashtags: Optional list of hashtags
            
        Returns:
            Dict with results for each platform
        """
        results = {}
        
        # Create tasks for parallel posting
        tasks = []
        
        if "twitter" in platforms and self.twitter.is_configured():
            tasks.append(("twitter", self.twitter.post_video(video_path, caption, hashtags)))
        
        if "instagram" in platforms and self.instagram.is_configured():
            # Post to both feed and reels
            tasks.append(("instagram_feed", self.instagram.post_video_to_feed(video_path, caption, hashtags)))
            tasks.append(("instagram_reels", self.instagram.post_video_to_reels(video_path, caption, hashtags)))
        
        if "facebook" in platforms and self.facebook.is_configured():
            tasks.append(("facebook", self.facebook.post_video(video_path, caption, hashtags)))
        
        # Execute all tasks concurrently
        if tasks:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                posting_task = progress.add_task("[cyan]Posting to social media...", total=len(tasks))
                
                task_results = await asyncio.gather(
                    *[task[1] for task in tasks],
                    return_exceptions=True
                )
                
                for (platform, _), result in zip(tasks, task_results):
                    if isinstance(result, Exception):
                        results[platform] = {
                            "success": False,
                            "error": str(result),
                            "platform": platform
                        }
                    else:
                        results[platform] = result
                    
                    progress.update(posting_task, advance=1)
        
        return results
    
    async def run_workflow(
        self,
        prompt: str,
        platforms: List[str] = None,
        caption: Optional[str] = None,
        hashtags: Optional[List[str]] = None,
        duration: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Run the complete workflow: generate video and post to social media.
        
        Args:
            prompt: Video generation prompt
            platforms: List of platforms to post to (default: all configured)
            caption: Post caption (default: use prompt)
            hashtags: Optional list of hashtags
            duration: Optional video duration
            
        Returns:
            Dict containing workflow results
        """
        # Default platforms
        if platforms is None:
            platforms = []
            if self.twitter.is_configured():
                platforms.append("twitter")
            if self.instagram.is_configured():
                platforms.append("instagram")
            if self.facebook.is_configured():
                platforms.append("facebook")
        
        # Default caption
        if caption is None:
            caption = prompt[:200] + "..." if len(prompt) > 200 else prompt
        
        console.print("\n[bold cyan]🤖 AI Video Generation Agent[/bold cyan]\n")
        console.print(f"[bold]Prompt:[/bold] {prompt}")
        console.print(f"[bold]Platforms:[/bold] {', '.join(platforms)}")
        console.print(f"[bold]Caption:[/bold] {caption}")
        if hashtags:
            console.print(f"[bold]Hashtags:[/bold] {', '.join(['#' + tag for tag in hashtags])}")
        console.print()
        
        # Generate video
        try:
            video_result = await self.generate_video(prompt, duration)
            video_path = video_result["file_path"]
            
            # Display video info
            table = Table(title="Generated Video Info")
            table.add_column("Property", style="cyan")
            table.add_column("Value", style="green")
            
            table.add_row("Video ID", video_result["video_id"])
            table.add_row("Duration", f"{video_result['duration']}s")
            table.add_row("Resolution", video_result["resolution"])
            table.add_row("FPS", str(video_result["fps"]))
            table.add_row("File Path", video_path)
            
            console.print(table)
            console.print()
            
        except Exception as e:
            logger.error(f"Video generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "stage": "video_generation"
            }
        
        # Post to social media
        if platforms:
            post_results = await self.post_to_platforms(
                video_path,
                caption,
                platforms,
                hashtags
            )
            
            # Display posting results
            results_table = Table(title="Social Media Posting Results")
            results_table.add_column("Platform", style="cyan")
            results_table.add_column("Status", style="bold")
            results_table.add_column("URL/Error")
            
            for platform, result in post_results.items():
                if result["success"]:
                    status = "[green]✓ Success[/green]"
                    info = result.get("post_url", result.get("post_id", "Posted"))
                else:
                    status = "[red]✗ Failed[/red]"
                    info = result.get("error", "Unknown error")
                
                results_table.add_row(platform, status, info)
            
            console.print(results_table)
        else:
            post_results = {}
            console.print("[yellow]No platforms configured for posting[/yellow]")
        
        return {
            "success": True,
            "video": video_result,
            "posts": post_results,
            "timestamp": datetime.utcnow().isoformat()
        }


# CLI Interface
@click.group()
def cli():
    """AI Video Generation Agent CLI."""
    pass


@cli.command()
@click.option("--prompt", "-p", required=True, help="Video generation prompt")
@click.option("--caption", "-c", help="Post caption (default: use prompt)")
@click.option("--platforms", "-pl", multiple=True, 
              type=click.Choice(["twitter", "instagram", "facebook"]),
              help="Platforms to post to")
@click.option("--hashtags", "-h", multiple=True, help="Hashtags to include")
@click.option("--duration", "-d", type=int, help="Video duration in seconds")
def generate(prompt, caption, platforms, hashtags, duration):
    """Generate video and post to social media."""
    agent = VideoGenerationAgent()
    
    async def run():
        await agent.run_workflow(
            prompt=prompt,
            platforms=list(platforms) if platforms else None,
            caption=caption,
            hashtags=list(hashtags) if hashtags else None,
            duration=duration
        )
    
    asyncio.run(run())


@cli.command()
@click.option("--prompt", "-p", required=True, help="Video generation prompt")
@click.option("--duration", "-d", type=int, help="Video duration in seconds")
def video_only(prompt, duration):
    """Generate video without posting to social media."""
    agent = VideoGenerationAgent()
    
    async def run():
        await agent.generate_video(prompt, duration)
    
    asyncio.run(run())


@cli.command()
def web():
    """Start the web interface."""
    try:
        port = get_port_with_fallback(8080)
        console.print(f"[cyan]Starting web interface on port {port}...[/cyan]")
        console.print(f"[green]🌐 Open your browser and go to: http://localhost:{port}[/green]")
        console.print("[yellow]🛑 Press Ctrl+C to stop the server[/yellow]")
        
        from ui.web_app import app
        app.run(host="0.0.0.0", port=port, debug=False)
        
    except RuntimeError as e:
        console.print(f"[red]❌ Failed to start web server: {e}[/red]")
        console.print("[yellow]💡 Try closing other applications that might be using ports 8080-8089[/yellow]")
        return 1


@cli.command()
def check_config():
    """Check service configuration status."""
    agent = VideoGenerationAgent()
    
    table = Table(title="Service Configuration Status")
    table.add_column("Service", style="cyan")
    table.add_column("Status", style="bold")
    table.add_column("Details")
    
    # Check Gemini
    gemini_status = "[green]✓ Configured[/green]" if settings.gemini_api_key else "[red]✗ Not configured[/red]"
    table.add_row("Gemini", gemini_status, "API key " + ("present" if settings.gemini_api_key else "missing"))
    
    # Check Twitter
    twitter_status = "[green]✓ Configured[/green]" if agent.twitter.is_configured() else "[red]✗ Not configured[/red]"
    table.add_row("Twitter/X", twitter_status, "Credentials " + ("complete" if agent.twitter.is_configured() else "missing"))
    
    # Check Instagram
    instagram_status = "[green]✓ Configured[/green]" if agent.instagram.is_configured() else "[red]✗ Not configured[/red]"
    table.add_row("Instagram", instagram_status, "Credentials " + ("complete" if agent.instagram.is_configured() else "missing"))
    
    # Check Facebook
    facebook_status = "[green]✓ Configured[/green]" if agent.facebook.is_configured() else "[red]✗ Not configured[/red]"
    table.add_row("Facebook", facebook_status, "Credentials " + ("complete" if agent.facebook.is_configured() else "missing"))
    
    console.print(table)


if __name__ == "__main__":
    cli()
