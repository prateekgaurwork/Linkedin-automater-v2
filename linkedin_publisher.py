import json
import logging
import time
from datetime import datetime
from typing import Dict, Any, Optional

import requests

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LinkedInPublisher:
    """Publishes posts to LinkedIn using API v2"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.access_token = config['api_keys']['linkedin_access_token']
        self.user_id = config['api_keys']['linkedin_user_id']
        self.max_retries = 3
        self.retry_delay = 5
        
    def publish_post(self, post_text: str) -> Optional[Dict[str, Any]]:
        """Publish a post to LinkedIn with retry logic"""
        
        if not self.access_token or not self.user_id:
            logger.error("LinkedIn credentials not configured")
            return None
        
        logger.info("Publishing post to LinkedIn...")
        logger.info(f"Post length: {len(post_text)} characters")
        
        # Validate post length (LinkedIn limit is 3000 characters)
        if len(post_text) > 3000:
            logger.error(f"Post too long: {len(post_text)} characters (max 3000)")
            post_text = post_text[:2950] + "... [Read more]"
            logger.info(f"Truncated to {len(post_text)} characters")
        
        # LinkedIn API v2 endpoint for shares
        url = "https://api.linkedin.com/v2/ugcPosts"
        
        # Prepare post data
        post_data = {
            "author": f"urn:li:person:{self.user_id}",
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": post_text
                    },
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            }
        }
        
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
            "LinkedIn-Version": "202401"
        }
        
        # Retry logic
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    url,
                    json=post_data,
                    headers=headers,
                    timeout=30
                )
                
                if response.status_code == 201:
                    response_data = response.json()
                    post_id = response_data.get("id", "")
                    
                    logger.info(f"✓ Successfully published to LinkedIn!")
                    logger.info(f"Post ID: {post_id}")
                    
                    return {
                        "success": True,
                        "linkedin_post_id": post_id,
                        "posted_at": datetime.now().isoformat(),
                        "response": response_data
                    }
                
                elif response.status_code == 429:
                    # Rate limit hit
                    retry_after = int(response.headers.get('Retry-After', self.retry_delay * (attempt + 1)))
                    logger.warning(f"Rate limit hit. Retrying after {retry_after} seconds...")
                    time.sleep(retry_after)
                    continue
                
                elif response.status_code in [401, 403]:
                    # Authentication/Authorization error - don't retry
                    logger.error(f"Authentication error: {response.status_code}")
                    logger.error(f"Response: {response.text}")
                    logger.error("Please check your access token and permissions")
                    return {
                        "success": False,
                        "error": f"Authentication error: {response.status_code}",
                        "response": response.text
                    }
                
                else:
                    logger.error(f"LinkedIn API error: {response.status_code}")
                    logger.error(f"Response: {response.text}")
                    
                    if attempt < self.max_retries - 1:
                        wait_time = self.retry_delay * (attempt + 1)
                        logger.info(f"Retrying in {wait_time} seconds... (Attempt {attempt + 2}/{self.max_retries})")
                        time.sleep(wait_time)
                        continue
                    
                    return {
                        "success": False,
                        "error": f"API error: {response.status_code}",
                        "response": response.text
                    }
                    
            except requests.exceptions.Timeout:
                logger.error(f"Request timeout (attempt {attempt + 1}/{self.max_retries})")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                return {
                    "success": False,
                    "error": "Request timeout"
                }
            
            except requests.exceptions.ConnectionError:
                logger.error(f"Connection error (attempt {attempt + 1}/{self.max_retries})")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                return {
                    "success": False,
                    "error": "Connection error"
                }
            
            except Exception as e:
                logger.error(f"Unexpected error publishing to LinkedIn: {str(e)}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                return {
                    "success": False,
                    "error": str(e)
                }
        
        return {
            "success": False,
            "error": "Max retries exceeded"
        }
    
    def test_connection(self) -> bool:
        """Test LinkedIn API connection"""
        
        if not self.access_token or not self.user_id:
            logger.error("LinkedIn credentials not configured")
            return False
        
        logger.info("Testing LinkedIn API connection...")
        
        # Use the userinfo endpoint which is more reliable
        url = "https://api.linkedin.com/v2/userinfo"
        
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                profile_data = response.json()
                logger.info("✓ LinkedIn API connection successful!")
                logger.info(f"User: {profile_data.get('name', 'Unknown')}")
                logger.info(f"Email: {profile_data.get('email', 'N/A')}")
                return True
            else:
                logger.error(f"LinkedIn API test failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                
                if response.status_code == 401:
                    logger.error("⚠ Access token is invalid or expired")
                    logger.error("Please regenerate your LinkedIn access token")
                elif response.status_code == 403:
                    logger.error("⚠ Access token lacks required permissions")
                    logger.error("Required scopes: w_member_social, r_liteprofile (or openid, profile, email)")
                
                return False
                
        except requests.exceptions.Timeout:
            logger.error("LinkedIn API test timeout")
            return False
        except requests.exceptions.ConnectionError:
            logger.error("LinkedIn API connection failed - check your internet connection")
            return False
        except Exception as e:
            logger.error(f"Error testing LinkedIn connection: {str(e)}")
            return False


def test_publisher():
    """Test the LinkedIn publisher"""
    import os
    
    if not os.path.exists('config.json'):
        print("❌ config.json not found!")
        return
    
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    publisher = LinkedInPublisher(config)
    
    # Test connection
    if publisher.test_connection():
        print("\n✓ LinkedIn API connection successful!")
        print("\n⚠ To test posting, uncomment the test post code below")
        print("⚠ This will create a REAL post on your LinkedIn profile")
        
        # Uncomment below to test actual posting (WARNING: Creates real post!)
        # test_post = """🚀 Testing LinkedIn Automation System
        # 
        # This is a test post to verify the automation is working correctly.
        # 
        # #Testing #Automation #AI"""
        # 
        # result = publisher.publish_post(test_post)
        # print(f"\nPublish result: {json.dumps(result, indent=2)}")
    else:
        print("\n❌ LinkedIn API connection failed!")
        print("\nTroubleshooting steps:")
        print("1. Check your access token is valid and not expired")
        print("2. Verify you have the correct permissions (w_member_social)")
        print("3. Ensure your LinkedIn app is approved for posting")


if __name__ == '__main__':
    test_publisher()