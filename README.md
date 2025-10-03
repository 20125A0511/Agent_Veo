# AI Video Generation Agent

An AI-powered agent that generates videos using Google's Gemini Veo and automatically posts them to social media platforms.

## ✅ Status: Ready to Use!

The agent is fully functional and all dependencies have been successfully installed. The only thing needed is to add your API keys to the `.env` file.

## Features
- 🎬 Generate AI videos from text prompts using Gemini Veo
- 📱 Automatic posting to X (Twitter), Instagram, and Facebook
- 🖥️ Both CLI and Web interfaces
- 🔄 Async processing for better performance
- 📝 Comprehensive logging and error handling
- 🎨 Beautiful, modern UI with real-time progress tracking

## Prerequisites
- Python 3.8 or higher
- API keys for the services you want to use

## Setup

1. **Clone the repository and navigate to the project:**
```bash
cd /Users/charan/Desktop/Agent_vi
```

2. **Create a virtual environment (recommended):**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Configure API credentials:**
   - Copy `env.example` to `.env`:
     ```bash
     cp env.example .env
     ```
   - Edit `.env` and add your API keys (see Configuration section below)

5. **Check configuration status:**
```bash
python agent.py check-config
```

## Configuration

### Getting API Keys

1. **Google Gemini API Key:**
   - Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Create a new API key
   - Note: Gemini Veo is currently in limited access. The agent uses placeholder generation until Veo becomes available.

2. **Twitter/X API Credentials:**
   - Go to [Twitter Developer Portal](https://developer.twitter.com/)
   - Create a new app and get your API keys
   - You need: API Key, API Secret, Access Token, Access Token Secret

3. **Instagram Credentials:**
   - Uses unofficial API (instagrapi)
   - Simply use your Instagram username and password
   - Consider using a dedicated account for automation

4. **Facebook API:**
   - Visit [Facebook Developers](https://developers.facebook.com/)
   - Create an app and get a Page Access Token
   - You need: Page ID and Access Token

### Environment Variables

**🔒 Security First**: This project is designed to be safe for GitHub upload. All sensitive credentials are stored in environment variables.

1. **Copy the template**:
   ```bash
   cp env.example .env
   ```

2. **Edit `.env` with your credentials**:
   - Open `.env` in your preferred editor
   - Replace placeholder values with your actual API keys
   - **Never commit the `.env` file to version control**

3. **Required vs Optional Services**:
   - **Required**: `GEMINI_API_KEY` (for video generation)
   - **Optional**: Twitter, Instagram, Facebook credentials (only needed if posting to those platforms)

4. **Credential Format Validation**:
   - The application includes built-in validation for credential formats
   - Run `python agent.py check-config` to verify your setup

**📋 See `env.example` for the complete template with detailed comments and format specifications.**

### 🔐 Security Verification

Before uploading to GitHub, verify that your codebase is secure:

1. **Check for sensitive files**:
   ```bash
   # Ensure no .env file exists in the repository
   ls -la | grep "\.env"
   
   # Should only show env.example, not .env
   ```

2. **Verify .gitignore is working**:
   ```bash
   git status --ignored
   ```

3. **Security checklist**:
   - ✅ No actual API keys in any files
   - ✅ `.env` file is gitignored
   - ✅ Only `env.example` with placeholders exists
   - ✅ All credentials loaded via environment variables
   - ✅ No hardcoded secrets in source code

## Usage

### CLI Commands

1. **Generate and post a video:**
```bash
python agent.py generate \
  --prompt "A magical forest with glowing butterflies" \
  --caption "AI-generated magical forest scene" \
  --platforms twitter instagram facebook \
  --hashtags ai art video magic
```

2. **Generate video only (no posting):**
```bash
python agent.py video-only \
  --prompt "Underwater coral reef with colorful fish" \
  --duration 20
```

3. **Start web interface:**
```bash
python agent.py web
```
The system will automatically find an available port (starting from 8080) and display the URL to open in your browser.

4. **Check service configuration:**
```bash
python agent.py check-config
```

### Web Interface

The web interface provides:
- Easy-to-use form for video generation
- Real-time progress tracking
- Video preview and history
- Platform selection with configuration status
- Error handling with user-friendly messages

### API Endpoints (for developers)

- `POST /api/generate` - Generate a video
- `POST /api/post` - Post existing video to social media
- `POST /api/workflow` - Complete workflow (generate + post)
- `GET /api/videos` - List generated videos
- `GET /api/config/status` - Check service configuration

## Project Structure

```
Agent_vi/
├── agent.py              # Main agent orchestrator
├── config/
│   ├── __init__.py
│   └── settings.py       # Configuration management
├── services/
│   ├── __init__.py
│   ├── gemini_service.py # Gemini Veo integration
│   ├── twitter_service.py # Twitter/X API
│   ├── instagram_service.py # Instagram posting
│   └── facebook_service.py # Facebook API
├── ui/
│   ├── web_app.py        # Flask web application
│   ├── templates/        # HTML templates
│   └── static/           # CSS/JS assets
├── utils/
│   ├── __init__.py
│   ├── video_utils.py    # Video processing utilities
│   └── webhook.py        # Webhook notifications
├── logs/                 # Application logs
├── temp/                 # Temporary files
├── output/               # Generated videos
└── requirements.txt      # Python dependencies
```

## Troubleshooting

1. **Import errors:** Make sure you've activated your virtual environment and installed all requirements.

2. **API errors:** Check that your API keys are correctly set in the `.env` file.

3. **Video generation fails:** Currently using placeholder generation as Gemini Veo is not publicly available.

4. **Social media posting fails:** Verify your credentials and check the logs in the `logs/` directory.

5. **Port already in use:** Change the port in `agent.py web` command or kill the process using the port.

## Notes

- The agent includes comprehensive error handling and logging
- All operations are asynchronous for better performance
- Videos are saved in the `output/` directory
- Logs are stored in the `logs/` directory with daily rotation
- The Instagram integration uses an unofficial API, use at your own risk
- Respect platform rate limits and terms of service

## Future Enhancements

- Support for more video generation models
- Advanced video editing capabilities
- Scheduling and batch processing
- Analytics dashboard
- More social media platforms
