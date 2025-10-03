#!/usr/bin/env python3
"""Twitter API credentials debugger."""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def validate_twitter_credentials():
    """Validate Twitter API credentials format."""
    print("🔍 Twitter API Credentials Validator")
    print("=" * 40)
    
    # Get credentials
    api_key = os.getenv('TWITTER_API_KEY', '')
    api_secret = os.getenv('TWITTER_API_SECRET', '')
    access_token = os.getenv('TWITTER_ACCESS_TOKEN', '')
    access_token_secret = os.getenv('TWITTER_ACCESS_TOKEN_SECRET', '')
    
    print(f"API Key: {'✓' if api_key else '✗'} {'Present' if api_key else 'Missing'}")
    print(f"API Secret: {'✓' if api_secret else '✗'} {'Present' if api_secret else 'Missing'}")
    print(f"Access Token: {'✓' if access_token else '✗'} {'Present' if access_token else 'Missing'}")
    print(f"Access Token Secret: {'✓' if access_token_secret else '✗'} {'Present' if access_token_secret else 'Missing'}")
    print()
    
    # Check if all are present
    if not all([api_key, api_secret, access_token, access_token_secret]):
        print("❌ Missing credentials! Please add all Twitter API credentials to .env file")
        return False
    
    # Check format
    issues = []
    
    if len(api_key) != 25:
        issues.append(f"API Key should be 25 characters, got {len(api_key)}")
    
    if len(api_secret) != 50:
        issues.append(f"API Secret should be 50 characters, got {len(api_secret)}")
    
    # Access Token can be 50-51 characters and may contain hyphens
    if len(access_token) < 50 or len(access_token) > 51:
        issues.append(f"Access Token should be 50-51 characters, got {len(access_token)}")
    
    if len(access_token_secret) < 40 or len(access_token_secret) > 50:
        issues.append(f"Access Token Secret should be 40-50 characters, got {len(access_token_secret)}")
    
    if not api_key.isalnum():
        issues.append("API Key should contain only alphanumeric characters")
    
    if not api_secret.isalnum():
        issues.append("API Secret should contain only alphanumeric characters")
    
    # Access Token can contain hyphens (user_id-token format)
    if not access_token.replace('-', '').isalnum():
        issues.append("Access Token should contain only alphanumeric characters and hyphens")
    
    if not access_token_secret.isalnum():
        issues.append("Access Token Secret should contain only alphanumeric characters")
    
    if issues:
        print("❌ Format issues found:")
        for issue in issues:
            print(f"  - {issue}")
        return False
    
    print("✅ All credentials are present and formatted correctly!")
    print()
    print("🔧 If you're still getting authentication errors, check:")
    print("1. Your Twitter Developer App is approved and active")
    print("2. You have the correct permissions (Read and Write)")
    print("3. Your app is not suspended")
    print("4. You're using the correct environment (Development/Production)")
    print("5. No extra spaces or quotes in your .env file")
    
    return True

if __name__ == "__main__":
    validate_twitter_credentials()
