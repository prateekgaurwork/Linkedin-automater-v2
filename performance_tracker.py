import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List

import requests

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PerformanceTracker:
    """Tracks LinkedIn post performance"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.access_token = config['api_keys']['linkedin_access_token']
        
    def track_post_performance(self, linkedin_post_id: str) -> Optional[Dict[str, Any]]:
        """Track performance metrics for a LinkedIn post"""
        
        if not self.access_token or not linkedin_post_id:
            logger.error("Missing credentials or post ID")
            return None
        
        logger.info(f"Tracking performance for post: {linkedin_post_id}")
        
        # LinkedIn API endpoint for post analytics
        url = f"https://api.linkedin.com/v2/socialActions/{linkedin_post_id}"
        
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                # Extract metrics
                metrics = {
                    "checked_at": datetime.now().isoformat(),
                    "impressions": data.get("impressions", 0),
                    "reactions": data.get("likesSummary", {}).get("totalLikes", 0),
                    "comments": data.get("commentsSummary", {}).get("totalComments", 0),
                    "shares": data.get("sharesSummary", {}).get("totalShares", 0),
                    "clicks": data.get("clicksSummary", {}).get("totalClicks", 0)
                }
                
                # Calculate engagement rate
                if metrics["impressions"] > 0:
                    total_engagements = (
                        metrics["reactions"] + 
                        metrics["comments"] + 
                        metrics["shares"]
                    )
                    metrics["engagement_rate"] = round(
                        (total_engagements / metrics["impressions"]) * 100, 2
                    )
                else:
                    metrics["engagement_rate"] = 0.0
                
                logger.info(f"Performance: {metrics['impressions']} impressions, "
                          f"{metrics['engagement_rate']}% engagement")
                
                return metrics
            else:
                logger.error(f"LinkedIn API error: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error tracking performance: {str(e)}")
            return None
    
    def update_post_performance(self, posts_file: str, post_id: str, metrics: Dict[str, Any]):
        """Update performance metrics in posts.json"""
        
        try:
            # Load existing posts
            with open(posts_file, 'r') as f:
                posts_data = json.load(f)
            
            # Find and update the post
            for post in posts_data['posts']:
                if post['id'] == post_id:
                    post['performance'] = metrics
                    post['last_updated'] = datetime.now().isoformat()
                    break
            
            # Save updated data
            with open(posts_file, 'w') as f:
                json.dump(posts_data, f, indent=2)
            
            logger.info(f"Updated performance for post {post_id}")
            
        except Exception as e:
            logger.error(f"Error updating post performance: {str(e)}")
    
    def track_all_recent_posts(self, posts_file: str, hours: int = 24):
        """Track performance for all recent posts"""
        
        try:
            # Load posts
            with open(posts_file, 'r') as f:
                posts_data = json.load(f)
            
            # Filter recent posts
            now = datetime.now()
            tracked_count = 0
            
            for post in posts_data['posts']:
                if post['status'] != 'posted' or not post.get('linkedin_post_id'):
                    continue
                
                # Check if post is within tracking window
                posted_at = datetime.fromisoformat(post['posted_at'])
                hours_since_post = (now - posted_at).total_seconds() / 3600
                
                if hours_since_post <= hours:
                    # Track performance
                    metrics = self.track_post_performance(post['linkedin_post_id'])
                    
                    if metrics:
                        self.update_post_performance(posts_file, post['id'], metrics)
                        tracked_count += 1
            
            logger.info(f"Tracked performance for {tracked_count} recent posts")
            
        except Exception as e:
            logger.error(f"Error tracking recent posts: {str(e)}")
    
    def get_performance_summary(self, posts_file: str, days: int = 30) -> Dict[str, Any]:
        """Get performance summary for dashboard"""
        
        try:
            with open(posts_file, 'r') as f:
                posts_data = json.load(f)
            
            # Filter posts from last N days
            now = datetime.now()
            recent_posts = []
            
            for post in posts_data['posts']:
                if post['status'] == 'posted' and post.get('posted_at'):
                    posted_at = datetime.fromisoformat(post['posted_at'])
                    days_since_post = (now - posted_at).days
                    
                    if days_since_post <= days:
                        recent_posts.append(post)
            
            if not recent_posts:
                return {
                    "total_posts": 0,
                    "avg_impressions": 0,
                    "avg_engagement_rate": 0,
                    "total_reactions": 0,
                    "total_comments": 0,
                    "total_shares": 0
                }
            
            # Calculate summary statistics
            total_impressions = sum(p['performance'].get('impressions', 0) for p in recent_posts)
            total_reactions = sum(p['performance'].get('reactions', 0) for p in recent_posts)
            total_comments = sum(p['performance'].get('comments', 0) for p in recent_posts)
            total_shares = sum(p['performance'].get('shares', 0) for p in recent_posts)
            
            avg_engagement_rate = sum(
                p['performance'].get('engagement_rate', 0) for p in recent_posts
            ) / len(recent_posts)
            
            return {
                "total_posts": len(recent_posts),
                "avg_impressions": round(total_impressions / len(recent_posts)),
                "avg_engagement_rate": round(avg_engagement_rate, 2),
                "total_reactions": total_reactions,
                "total_comments": total_comments,
                "total_shares": total_shares,
                "best_post": max(recent_posts, key=lambda p: p['performance'].get('impressions', 0))
            }
            
        except Exception as e:
            logger.error(f"Error getting performance summary: {str(e)}")
            return {}


def test_tracker():
    """Test the performance tracker"""
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    tracker = PerformanceTracker(config)
    
    # Test with a sample post ID (replace with actual ID for testing)
    # post_id = "urn:li:share:1234567890"
    # metrics = tracker.track_post_performance(post_id)
    # print(f"\nPerformance Metrics: {json.dumps(metrics, indent=2)}")
    
    print("\n✓ Performance Tracker initialized successfully")


if __name__ == '__main__':
    test_tracker()