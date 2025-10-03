"""Web interface for the AI Video Generation Agent."""

import os
import asyncio
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
from loguru import logger
import json

from agent import VideoGenerationAgent
from config import settings
from utils import get_port_with_fallback


app = Flask(__name__)
CORS(app)

# Configure upload settings
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size


# Global agent instance
agent = VideoGenerationAgent()


@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')


@app.route('/api/config/status', methods=['GET'])
def get_config_status():
    """Get configuration status for all services."""
    return jsonify({
        'gemini': bool(settings.gemini_api_key),
        'twitter': agent.twitter.is_configured(),
        'instagram': agent.instagram.is_configured(),
        'facebook': agent.facebook.is_configured()
    })


@app.route('/api/generate', methods=['POST'])
def generate_video():
    """Generate a video from a prompt."""
    data = request.get_json()
    
    if not data or 'prompt' not in data:
        return jsonify({'error': 'No prompt provided'}), 400
    
    prompt = data['prompt']
    duration = data.get('duration')
    
    # Run async task in sync context
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        result = loop.run_until_complete(
            agent.generate_video(prompt, duration)
        )
        return jsonify(result)
    except Exception as e:
        logger.error(f"Video generation failed: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        loop.close()


@app.route('/api/post', methods=['POST'])
def post_to_social():
    """Post a video to social media platforms."""
    data = request.get_json()
    
    required = ['video_path', 'caption', 'platforms']
    if not all(field in data for field in required):
        return jsonify({'error': 'Missing required fields'}), 400
    
    video_path = data['video_path']
    caption = data['caption']
    platforms = data['platforms']
    hashtags = data.get('hashtags', [])
    
    # Validate video exists
    if not os.path.exists(video_path):
        return jsonify({'error': 'Video file not found'}), 404
    
    # Run async task in sync context
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        results = loop.run_until_complete(
            agent.post_to_platforms(video_path, caption, platforms, hashtags)
        )
        return jsonify(results)
    except Exception as e:
        logger.error(f"Social media posting failed: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        loop.close()


@app.route('/api/workflow', methods=['POST'])
def run_workflow():
    """Run the complete workflow: generate and post."""
    data = request.get_json()
    
    if not data or 'prompt' not in data:
        return jsonify({'error': 'No prompt provided'}), 400
    
    prompt = data['prompt']
    platforms = data.get('platforms')
    caption = data.get('caption')
    hashtags = data.get('hashtags')
    duration = data.get('duration')
    
    # Run async task in sync context
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        result = loop.run_until_complete(
            agent.run_workflow(prompt, platforms, caption, hashtags, duration)
        )
        return jsonify(result)
    except Exception as e:
        logger.error(f"Workflow failed: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        loop.close()


@app.route('/api/videos', methods=['GET'])
def list_videos():
    """List generated videos."""
    try:
        videos = []
        output_dir = Path(settings.output_dir)
        
        if output_dir.exists():
            for video_file in output_dir.glob("*.mp4"):
                videos.append({
                    'filename': video_file.name,
                    'path': str(video_file),
                    'size': video_file.stat().st_size,
                    'created': video_file.stat().st_ctime
                })
        
        # Sort by creation time (newest first)
        videos.sort(key=lambda x: x['created'], reverse=True)
        
        return jsonify(videos)
    except Exception as e:
        logger.error(f"Failed to list videos: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/video/<filename>', methods=['GET'])
def serve_video(filename):
    """Serve a video file."""
    try:
        secure_name = secure_filename(filename)
        video_path = Path(settings.output_dir) / secure_name
        
        if not video_path.exists():
            return jsonify({'error': 'Video not found'}), 404
        
        return send_file(str(video_path), mimetype='video/mp4')
    except Exception as e:
        logger.error(f"Failed to serve video: {e}")
        return jsonify({'error': str(e)}), 500


@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large error."""
    return jsonify({'error': 'File too large. Maximum size is 500MB.'}), 413


@app.errorhandler(500)
def internal_error(error):
    """Handle internal server errors."""
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    try:
        port = get_port_with_fallback(8080)
        print(f"\n🌐 Starting web interface on port {port}")
        print(f"📱 Open your browser and go to: http://localhost:{port}")
        print("🛑 Press Ctrl+C to stop the server\n")
        app.run(debug=True, host='0.0.0.0', port=port)
    except RuntimeError as e:
        logger.error(f"Failed to start web server: {e}")
        print(f"\n❌ Error: {e}")
        print("💡 Try closing other applications that might be using ports 8080-8089")
