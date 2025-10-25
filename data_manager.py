import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataManager:
    """Manages JSON file storage for posts and performance data"""
    
    def __init__(self, posts_file: str = 'posts.json', performance_file: str = 'performance.json'):
        self.posts_file = posts_file
        self.performance_file = performance_file
        
        # Initialize files if they don't exist
        self._initialize_files()
    
    def _initialize_files(self):
        """Initialize JSON files with default structure"""
        
        # Initialize posts.json
        if not os.path.exists(self.posts_file):
            default_posts = {
                "posts": [],
                "last_updated": datetime.now().isoformat(),
                "total_posts": 0
            }
            with open(self.posts_file, 'w') as f:
                json.dump(default_posts, f, indent=2)
            logger.info(f"Initialized {self.posts_file}")
        
        # Initialize performance.json
        if not os.path.exists(self.performance_file):
            default_performance = {
                "summary": {
                    "total_impressions": 0,
                    "total_reactions": 0,
                    "total_comments": 0,
                    "total_shares": 0,
                    "avg_engagement_rate": 0.0,
                    "last_updated": datetime.now().isoformat()
                },
                "daily_stats": [],
                "best_performing_posts": []
            }
            with open(self.performance_file, 'w') as f:
                json.dump(default_performance, f, indent=2)
            logger.info(f"Initialized {self.performance_file}")
    
    def save_post(self, post_record: Dict[str, Any]):
        """Save a new post record"""
        
        try:
            # Load existing data
            with open(self.posts_file, 'r') as f:
                data = json.load(f)
            
            # Add new post
            data['posts'].append(post_record)
            data['total_posts'] = len(data['posts'])
            data['last_updated'] = datetime.now().isoformat()
            
            # Save updated data
            with open(self.posts_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Saved post: {post_record['id']}")
            
        except Exception as e:
            logger.error(f"Error saving post: {str(e)}")
    
    def update_post_status(self, post_id: str, status: str, **kwargs):
        """Update post status and additional fields"""
        
        try:
            with open(self.posts_file, 'r') as f:
                data = json.load(f)
            
            # Find and update post
            for post in data['posts']:
                if post['id'] == post_id:
                    post['status'] = status
                    post.update(kwargs)
                    break
            
            data['last_updated'] = datetime.now().isoformat()
            
            with open(self.posts_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Updated post {post_id}: status={status}")
            
        except Exception as e:
            logger.error(f"Error updating post: {str(e)}")
    
    def get_post(self, post_id: str) -> Dict[str, Any]:
        """Get a specific post by ID"""
        
        try:
            with open(self.posts_file, 'r') as f:
                data = json.load(f)
            
            for post in data['posts']:
                if post['id'] == post_id:
                    return post
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting post: {str(e)}")
            return None
    
    def get_recent_posts(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get posts from the last N days"""
        
        try:
            with open(self.posts_file, 'r') as f:
                data = json.load(f)
            
            cutoff_date = datetime.now() - timedelta(days=days)
            
            recent_posts = [
                post for post in data['posts']
                if datetime.fromisoformat(post['created_at']) >= cutoff_date
            ]
            
            return sorted(recent_posts, key=lambda x: x['created_at'], reverse=True)
            
        except Exception as e:
            logger.error(f"Error getting recent posts: {str(e)}")
            return []
    
    def get_today_post(self) -> Dict[str, Any]:
        """Get today's post if it exists"""
        
        try:
            with open(self.posts_file, 'r') as f:
                data = json.load(f)
            
            today = datetime.now().date()
            
            for post in reversed(data['posts']):
                post_date = datetime.fromisoformat(post['created_at']).date()
                if post_date == today:
                    return post
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting today's post: {str(e)}")
            return None
    
    def update_performance_summary(self):
        """Update performance summary statistics"""
        
        try:
            # Load posts data
            with open(self.posts_file, 'r') as f:
                posts_data = json.load(f)
            
            # Calculate summary statistics
            total_impressions = 0
            total_reactions = 0
            total_comments = 0
            total_shares = 0
            engagement_rates = []
            
            posted_posts = [p for p in posts_data['posts'] if p['status'] == 'posted']
            
            for post in posted_posts:
                perf = post.get('performance', {})
                total_impressions += perf.get('impressions', 0)
                total_reactions += perf.get('reactions', 0)
                total_comments += perf.get('comments', 0)
                total_shares += perf.get('shares', 0)
                
                if perf.get('engagement_rate'):
                    engagement_rates.append(perf['engagement_rate'])
            
            avg_engagement_rate = (
                sum(engagement_rates) / len(engagement_rates)
                if engagement_rates else 0.0
            )
            
            # Update performance file
            with open(self.performance_file, 'r') as f:
                perf_data = json.load(f)
            
            perf_data['summary'] = {
                "total_impressions": total_impressions,
                "total_reactions": total_reactions,
                "total_comments": total_comments,
                "total_shares": total_shares,
                "avg_engagement_rate": round(avg_engagement_rate, 2),
                "total_posts": len(posted_posts),
                "last_updated": datetime.now().isoformat()
            }
            
            # Get best performing posts
            best_posts = sorted(
                posted_posts,
                key=lambda x: x.get('performance', {}).get('impressions', 0),
                reverse=True
            )[:5]
            
            perf_data['best_performing_posts'] = [
                {
                    "id": post['id'],
                    "title": post['article']['title'],
                    "posted_at": post['posted_at'],
                    "impressions": post['performance'].get('impressions', 0),
                    "engagement_rate": post['performance'].get('engagement_rate', 0)
                }
                for post in best_posts
            ]
            
            with open(self.performance_file, 'w') as f:
                json.dump(perf_data, f, indent=2)
            
            logger.info("Updated performance summary")
            
        except Exception as e:
            logger.error(f"Error updating performance summary: {str(e)}")
    
    def cleanup_old_data(self, days: int = 90):
        """Remove posts older than N days"""
        
        try:
            with open(self.posts_file, 'r') as f:
                data = json.load(f)
            
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # Keep only recent posts
            data['posts'] = [
                post for post in data['posts']
                if datetime.fromisoformat(post['created_at']) >= cutoff_date
            ]
            
            data['total_posts'] = len(data['posts'])
            data['last_updated'] = datetime.now().isoformat()
            
            with open(self.posts_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Cleaned up posts older than {days} days")
            
        except Exception as e:
            logger.error(f"Error cleaning up old data: {str(e)}")


def test_data_manager():
    """Test the data manager"""
    manager = DataManager()
    
    # Test saving a post
    test_post = {
        'id': 'test_post_1',
        'created_at': datetime.now().isoformat(),
        'article': {
            'title': 'Test Article',
            'url': 'https://example.com/test'
        },
        'post': {
            'post_text': 'Test post content'
        },
        'status': 'pending',
        'performance': {}
    }
    
    manager.save_post(test_post)
    print("✓ Post saved successfully")
    
    # Test retrieving post
    retrieved = manager.get_post('test_post_1')
    print(f"✓ Retrieved post: {retrieved['id']}")
    
    # Test updating status
    manager.update_post_status('test_post_1', 'posted', posted_at=datetime.now().isoformat())
    print("✓ Post status updated")


if __name__ == '__main__':
    test_data_manager()