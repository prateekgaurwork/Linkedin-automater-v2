"""
Utility functions for LinkedIn Automation System
"""

import json
import logging
import os
from typing import Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)


def validate_config(config_path: str = 'config.json') -> bool:
    """Validate configuration file"""
    
    if not os.path.exists(config_path):
        logger.error(f"Configuration file not found: {config_path}")
        return False
    
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Check required keys
        required_keys = ['api_keys', 'content_sources', 'scheduling', 'scoring']
        for key in required_keys:
            if key not in config:
                logger.error(f"Missing required config key: {key}")
                return False
        
        # Check API keys
        api_keys = config['api_keys']
        required_api_keys = ['gemini_api_key', 'linkedin_access_token', 'linkedin_user_id']
        
        for key in required_api_keys:
            if not api_keys.get(key) or api_keys[key] == f'your_{key}_here':
                logger.error(f"API key not configured: {key}")
                return False
        
        # Validate scheduling times
        scheduling = config['scheduling']
        for time_key in ['fetch_time', 'post_time']:
            if time_key not in scheduling:
                logger.error(f"Missing scheduling config: {time_key}")
                return False
            
            try:
                hour, minute = map(int, scheduling[time_key].split(':'))
                if not (0 <= hour < 24 and 0 <= minute < 60):
                    raise ValueError
            except Exception:
                logger.error(f"Invalid time format for {time_key}: {scheduling[time_key]}")
                return False
        
        logger.info("✓ Configuration validated successfully")
        return True
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in config file: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"Error validating config: {str(e)}")
        return False


def initialize_data_files():
    """Initialize required data files if they don't exist"""
    
    files_created = []
    
    # Initialize posts.json
    if not os.path.exists('posts.json'):
        default_posts = {
            "posts": [],
            "last_updated": datetime.now().isoformat(),
            "total_posts": 0
        }
        with open('posts.json', 'w') as f:
            json.dump(default_posts, f, indent=2)
        files_created.append('posts.json')
        logger.info("Created posts.json")
    
    # Initialize performance.json
    if not os.path.exists('performance.json'):
        default_performance = {
            "summary": {
                "total_impressions": 0,
                "total_reactions": 0,
                "total_comments": 0,
                "total_shares": 0,
                "avg_engagement_rate": 0.0,
                "total_posts": 0,
                "avg_impressions": 0,
                "last_updated": datetime.now().isoformat()
            },
            "daily_stats": [],
            "best_performing_posts": []
        }
        with open('performance.json', 'w') as f:
            json.dump(default_performance, f, indent=2)
        files_created.append('performance.json')
        logger.info("Created performance.json")
    
    if files_created:
        logger.info(f"✓ Initialized {len(files_created)} data files")
    
    return files_created


def check_dependencies() -> Dict[str, bool]:
    """Check if all required dependencies are installed"""
    
    dependencies = {
        'flask': False,
        'requests': False,
        'apscheduler': False,
        'google.generativeai': False,
        'praw': False,
        'feedparser': False,
        'bs4': False
    }
    
    for package in dependencies.keys():
        try:
            __import__(package)
            dependencies[package] = True
        except ImportError:
            dependencies[package] = False
    
    all_installed = all(dependencies.values())
    
    if all_installed:
        logger.info("✓ All dependencies installed")
    else:
        logger.warning("⚠ Missing dependencies:")
        for package, installed in dependencies.items():
            if not installed:
                logger.warning(f"  - {package}")
    
    return dependencies


def run_system_checks() -> bool:
    """Run all system checks before starting"""
    
    logger.info("=" * 80)
    logger.info("RUNNING SYSTEM CHECKS")
    logger.info("=" * 80)
    
    checks_passed = True
    
    # 1. Check config file
    logger.info("\n1. Checking configuration...")
    if not validate_config():
        checks_passed = False
    
    # 2. Check dependencies
    logger.info("\n2. Checking dependencies...")
    deps = check_dependencies()
    if not all(deps.values()):
        checks_passed = False
    
    # 3. Initialize data files
    logger.info("\n3. Initializing data files...")
    initialize_data_files()
    
    # 4. Test API connections
    logger.info("\n4. Testing API connections...")
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        # Test Gemini API
        try:
            import google.generativeai as genai
            genai.configure(api_key=config['api_keys']['gemini_api_key'])
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content("Hello")
            if response.text:
                logger.info("  ✓ Gemini API connection successful")
        except Exception as e:
            logger.error(f"  ✗ Gemini API connection failed: {str(e)}")
            checks_passed = False
        
        # Test LinkedIn API
        try:
            from linkedin_publisher import LinkedInPublisher
            publisher = LinkedInPublisher(config)
            if publisher.test_connection():
                logger.info("  ✓ LinkedIn API connection successful")
            else:
                logger.error("  ✗ LinkedIn API connection failed")
                checks_passed = False
        except Exception as e:
            logger.error(f"  ✗ LinkedIn API test error: {str(e)}")
            checks_passed = False
            
    except Exception as e:
        logger.error(f"Error testing API connections: {str(e)}")
        checks_passed = False
    
    logger.info("\n" + "=" * 80)
    if checks_passed:
        logger.info("✓ ALL SYSTEM CHECKS PASSED")
    else:
        logger.error("✗ SOME SYSTEM CHECKS FAILED")
    logger.info("=" * 80 + "\n")
    
    return checks_passed


def create_config_from_env():
    """Create config.json from environment variables"""
    
    config = {
        "api_keys": {
            "gemini_api_key": os.getenv('GEMINI_API_KEY', ''),
            "linkedin_access_token": os.getenv('LINKEDIN_ACCESS_TOKEN', ''),
            "linkedin_user_id": os.getenv('LINKEDIN_USER_ID', ''),
            "reddit_client_id": os.getenv('REDDIT_CLIENT_ID', ''),
            "reddit_client_secret": os.getenv('REDDIT_CLIENT_SECRET', ''),
            "newsapi_key": os.getenv('NEWSAPI_KEY', '')
        },
        "content_sources": {
            "reddit_subreddits": [
                "artificial",
                "MachineLearning",
                "ChatGPT",
                "OpenAI",
                "Futurology",
                "singularity"
            ],
            "rss_feeds": [
                "https://techcrunch.com/category/artificial-intelligence/feed/",
                "https://venturebeat.com/ai/feed/",
                "https://www.technologyreview.com/feed/"
            ]
        },
        "scheduling": {
            "fetch_time": os.getenv('FETCH_TIME', '09:00'),
            "post_time": os.getenv('POST_TIME', '11:00'),
            "tracking_interval_hours": int(os.getenv('TRACKING_INTERVAL', '6'))
        },
        "scoring": {
            "min_score_threshold": float(os.getenv('MIN_SCORE_THRESHOLD', '7.0')),
            "max_articles_to_analyze": int(os.getenv('MAX_ARTICLES', '50'))
        },
        "flask": {
            "host": os.getenv('FLASK_HOST', '0.0.0.0'),
            "port": int(os.getenv('FLASK_PORT', '5000')),
            "debug": os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
        }
    }
    
    with open('config.json', 'w') as f:
        json.dump(config, f, indent=2)
    
    logger.info("✓ Created config.json from environment variables")
    return config


def backup_data_files():
    """Create backups of data files"""
    
    import shutil
    from datetime import datetime
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = f'backups/{timestamp}'
    
    os.makedirs(backup_dir, exist_ok=True)
    
    files_to_backup = ['posts.json', 'performance.json', 'config.json']
    backed_up = []
    
    for filename in files_to_backup:
        if os.path.exists(filename):
            backup_path = os.path.join(backup_dir, filename)
            shutil.copy2(filename, backup_path)
            backed_up.append(filename)
    
    if backed_up:
        logger.info(f"✓ Backed up {len(backed_up)} files to {backup_dir}")
    
    return backup_dir


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    run_system_checks()