#!/usr/bin/env python3
"""Detailed Twitter API test to diagnose authentication issues."""

import os
import tweepy
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_twitter_authentication():
    """Test Twitter API authentication with detailed error reporting."""
    print("🐦 Detailed Twitter API Authentication Test")
    print("=" * 50)
    
    # Get credentials
    api_key = os.getenv('TWITTER_API_KEY', '')
    api_secret = os.getenv('TWITTER_API_SECRET', '')
    access_token = os.getenv('TWITTER_ACCESS_TOKEN', '')
    access_token_secret = os.getenv('TWITTER_ACCESS_TOKEN_SECRET', '')
    
    print(f"API Key: {api_key[:5]}...{api_key[-5:] if len(api_key) >= 10 else api_key}")
    print(f"API Secret: {api_secret[:5]}...{api_secret[-5:] if len(api_secret) >= 10 else api_secret}")
    print(f"Access Token: {access_token[:10]}...{access_token[-10:] if len(access_token) >= 20 else access_token}")
    print(f"Access Token Secret: {access_token_secret[:5]}...{access_token_secret[-5:] if len(access_token_secret) >= 10 else access_token_secret}")
    print()
    
    try:
        print("🔧 Testing OAuth 1.0a authentication...")
        
        # Create OAuth handler
        auth = tweepy.OAuthHandler(api_key, api_secret)
        auth.set_access_token(access_token, access_token_secret)
        
        # Create API instance
        api = tweepy.API(auth, wait_on_rate_limit=True)
        
        print("✅ OAuth handler created successfully")
        
        # Test authentication
        print("🔍 Testing API authentication...")
        user = api.verify_credentials()
        
        print("✅ Authentication successful!")
        print(f"   Authenticated as: @{user.screen_name}")
        print(f"   User ID: {user.id}")
        print(f"   Name: {user.name}")
        print(f"   Followers: {user.followers_count}")
        
        return True
        
    except tweepy.Unauthorized as e:
        print("❌ Unauthorized (401): Invalid credentials")
        print(f"   Error: {e}")
        print("\n🔧 Possible solutions:")
        print("   - Check if your API keys are correct")
        print("   - Verify you copied the complete tokens")
        print("   - Make sure there are no extra spaces in .env file")
        return False
        
    except tweepy.Forbidden as e:
        print("❌ Forbidden (403): App permissions issue")
        print(f"   Error: {e}")
        print("\n🔧 Possible solutions:")
        print("   - Check your app permissions in Twitter Developer Portal")
        print("   - Make sure your app has 'Read and Write' permissions")
        print("   - Verify your app is not suspended")
        return False
        
    except tweepy.BadRequest as e:
        print("❌ Bad Request (400): Invalid request")
        print(f"   Error: {e}")
        print("\n🔧 Possible solutions:")
        print("   - Check your app is approved and active")
        print("   - Verify you're using the correct environment")
        print("   - Make sure your app has the right permissions")
        return False
        
    except tweepy.TooManyRequests as e:
        print("❌ Rate Limited (429): Too many requests")
        print(f"   Error: {e}")
        print("\n🔧 Solution: Wait and try again later")
        return False
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        print(f"   Error type: {type(e).__name__}")
        return False

if __name__ == "__main__":
    success = test_twitter_authentication()
    if success:
        print("\n🎉 Twitter API is working correctly!")
    else:
        print("\n💡 Check the suggestions above to fix the issue.")
