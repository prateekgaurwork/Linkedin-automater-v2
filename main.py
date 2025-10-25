#!/usr/bin/env python3
"""
LinkedIn Content Automation System
Main entry point with APScheduler for job scheduling
"""

import json
import logging
import sys
import os
from datetime import datetime, time as datetime_time
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from content_fetcher import ContentFetcher
from ai_analyzer import AIAnalyzer
from post_generator import PostGenerator
from linkedin_publisher import LinkedInPublisher
from performance_tracker import PerformanceTracker
from data_manager import DataManager
from utils import run_system_checks, backup_data_files

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('linkedin_automation.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class LinkedInAutomation:
    """Main automation system"""
    
    def __init__(self, config_file: str = 'config.json'):
        logger.info("Initializing LinkedIn Automation System...")
        
        # Load configuration
        with open(config_file, 'r') as f:
            self.config = json.load(f)
        
        # Initialize components with error handling
        try:
            self.fetcher = ContentFetcher(self.config)
            logger.info("✓ Content Fetcher initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Content Fetcher: {e}")
            raise
        
        try:
            self.analyzer = AIAnalyzer(self.config)
            logger.info("✓ AI Analyzer initialized")
        except Exception as e:
            logger.error(f"Failed to initialize AI Analyzer: {e}")
            raise
        
        try:
            self.generator = PostGenerator(self.config)
            logger.info("✓ Post Generator initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Post Generator: {e}")
            raise
        
        try:
            self.publisher = LinkedInPublisher(self.config)
            logger.info("✓ LinkedIn Publisher initialized")
        except Exception as e:
            logger.error(f"Failed to initialize LinkedIn Publisher: {e}")
            raise
        
        try:
            self.tracker = PerformanceTracker(self.config)
            logger.info("✓ Performance Tracker initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Performance Tracker: {e}")
            raise
        
        try:
            self.data_manager = DataManager()
            logger.info("✓ Data Manager initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Data Manager: {e}")
            raise
        
        # Initialize scheduler
        self.scheduler = BackgroundScheduler()
        
        logger.info("✓ System initialized successfully")
    
    def fetch_and_analyze_content(self):
        """Job: Fetch and analyze content (runs at 9 AM)"""
        logger.info("=" * 80)
        logger.info("STARTING CONTENT FETCH AND ANALYSIS JOB")
        logger.info(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 80)
        
        try:
            # Check if we already have a post for today
            today_post = self.data_manager.get_today_post()
            if today_post and today_post['status'] != 'failed':
                logger.info("Post already prepared for today, skipping fetch")
                return
            
            # Fetch content from all sources
            logger.info("Fetching content from all sources...")
            content_list = self.fetcher.fetch_all_content()
            
            if not content_list:
                logger.error("No content fetched, aborting job")
                return
            
            logger.info(f"Fetched {len(content_list)} articles")
            
            # Analyze content with AI
            logger.info("Analyzing content with AI...")
            analyzed_content = self.analyzer.analyze_content(content_list)
            
            if not analyzed_content:
                logger.error("No content passed quality threshold, aborting job")
                return
            
            logger.info(f"{len(analyzed_content)} articles passed quality threshold")
            
            # Select best article
            logger.info("Selecting best article...")
            best_article = self.analyzer.select_best_article(analyzed_content)
            
            if not best_article:
                logger.error("No article selected, aborting job")
                return
            
            # Generate LinkedIn post
            logger.info("Generating LinkedIn post...")
            generated_post = self.generator.generate_post(best_article)
            
            if not generated_post:
                logger.error("Failed to generate post, aborting job")
                return
            
            # Create post record
            post_record = self.generator.create_post_record(best_article, generated_post)
            
            # Save to JSON
            self.data_manager.save_post(post_record)
            
            logger.info("=" * 80)
            logger.info("✓ CONTENT FETCH AND ANALYSIS COMPLETED")
            logger.info(f"✓ Post prepared: {best_article['title'][:50]}...")
            logger.info(f"✓ Score: {best_article['final_score']:.1f}/10")
            logger.info(f"✓ Scheduled for posting at {self.config['scheduling']['post_time']}")
            logger.info("=" * 80)
            
        except Exception as e:
            logger.error(f"Error in fetch and analyze job: {str(e)}", exc_info=True)
    
    def publish_daily_post(self):
        """Job: Publish today's post (runs at 11 AM)"""
        logger.info("=" * 80)
        logger.info("STARTING DAILY POST PUBLISHING JOB")
        logger.info(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 80)
        
        try:
            # Get today's post
            today_post = self.data_manager.get_today_post()
            
            if not today_post:
                logger.error("No post prepared for today, aborting publish")
                logger.error("Make sure the fetch & analyze job ran successfully")
                return
            
            if today_post['status'] == 'posted':
                logger.info("Post already published today, skipping")
                return
            
            # Get post text
            post_text = today_post['post']['post_text']
            
            logger.info(f"Publishing post: {today_post['article']['title'][:50]}...")
            
            # Publish to LinkedIn
            result = self.publisher.publish_post(post_text)
            
            if result and result.get('success'):
                # Update post record
                self.data_manager.update_post_status(
                    today_post['id'],
                    'posted',
                    posted_at=result['posted_at'],
                    linkedin_post_id=result['linkedin_post_id']
                )
                
                logger.info("=" * 80)
                logger.info("✓ POST PUBLISHED SUCCESSFULLY")
                logger.info(f"✓ LinkedIn Post ID: {result['linkedin_post_id']}")
                logger.info(f"✓ Title: {today_post['article']['title'][:50]}...")
                logger.info(f"✓ Posted at: {result['posted_at']}")
                logger.info("=" * 80)
            else:
                error_msg = result.get('error', 'Unknown error') if result else 'No response'
                logger.error(f"Failed to publish post: {error_msg}")
                self.data_manager.update_post_status(
                    today_post['id'], 
                    'failed',
                    error=error_msg
                )
                
        except Exception as e:
            logger.error(f"Error in publish job: {str(e)}", exc_info=True)
    
    def track_performance(self):
        """Job: Track post performance (runs every 6 hours)"""
        logger.info("Starting performance tracking job...")
        logger.info(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        try:
            # Track all posts from last 24 hours
            self.tracker.track_all_recent_posts('posts.json', hours=24)
            
            # Update performance summary
            self.data_manager.update_performance_summary()
            
            logger.info("✓ Performance tracking completed")
            
        except Exception as e:
            logger.error(f"Error in performance tracking job: {str(e)}", exc_info=True)
    
    def cleanup_old_data(self):
        """Job: Clean up old data (runs daily at midnight)"""
        logger.info("Starting data cleanup job...")
        logger.info(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        try:
            # Backup before cleanup
            backup_dir = backup_data_files()
            logger.info(f"Data backed up to: {backup_dir}")
            
            # Clean up old data
            self.data_manager.cleanup_old_data(days=90)
            logger.info("✓ Data cleanup completed")
            
        except Exception as e:
            logger.error(f"Error in cleanup job: {str(e)}", exc_info=True)
    
    def setup_schedule(self):
        """Set up job schedule"""
        logger.info("Setting up job schedule...")
        
        # Parse times from config
        fetch_time = self.config['scheduling']['fetch_time']  # "09:00"
        post_time = self.config['scheduling']['post_time']    # "11:00"
        tracking_interval = self.config['scheduling']['tracking_interval_hours']  # 6
        
        fetch_hour, fetch_minute = map(int, fetch_time.split(':'))
        post_hour, post_minute = map(int, post_time.split(':'))
        
        # Schedule jobs
        
        # 1. Fetch and analyze content daily at configured time
        self.scheduler.add_job(
            self.fetch_and_analyze_content,
            CronTrigger(hour=fetch_hour, minute=fetch_minute),
            id='fetch_analyze',
            name='Fetch and Analyze Content',
            replace_existing=True
        )
        logger.info(f"✓ Scheduled: Fetch & Analyze at {fetch_time} daily")
        
        # 2. Publish post daily at configured time
        self.scheduler.add_job(
            self.publish_daily_post,
            CronTrigger(hour=post_hour, minute=post_minute),
            id='publish',
            name='Publish Daily Post',
            replace_existing=True
        )
        logger.info(f"✓ Scheduled: Publish Post at {post_time} daily")
        
        # 3. Track performance at configured interval
        self.scheduler.add_job(
            self.track_performance,
            'interval',
            hours=tracking_interval,
            id='track_performance',
            name='Track Performance',
            replace_existing=True
        )
        logger.info(f"✓ Scheduled: Track Performance every {tracking_interval} hours")
        
        # 4. Cleanup old data daily at midnight
        self.scheduler.add_job(
            self.cleanup_old_data,
            CronTrigger(hour=0, minute=0),
            id='cleanup',
            name='Cleanup Old Data',
            replace_existing=True
        )
        logger.info("✓ Scheduled: Cleanup at midnight daily")
        
        logger.info("✓ All jobs scheduled successfully")
    
    def start(self):
        """Start the automation system"""
        logger.info("=" * 80)
        logger.info("LINKEDIN AUTOMATION SYSTEM STARTING")
        logger.info("=" * 80)
        
        # Test LinkedIn connection
        logger.info("Testing LinkedIn API connection...")
        if self.publisher.test_connection():
            logger.info("✓ LinkedIn API connection successful")
        else:
            logger.warning("⚠ LinkedIn API connection failed - posts will not be published")
            logger.warning("⚠ Please check your LinkedIn credentials in config.json")
        
        # Set up schedule
        self.setup_schedule()
        
        # Start scheduler
        self.scheduler.start()
        
        logger.info("=" * 80)
        logger.info("✓ SYSTEM RUNNING")
        logger.info("=" * 80)
        logger.info("\nScheduled Jobs:")
        for job in self.scheduler.get_jobs():
            next_run = job.next_run_time.strftime('%Y-%m-%d %H:%M:%S') if job.next_run_time else 'N/A'
            logger.info(f"  - {job.name}: Next run at {next_run}")
        logger.info("\nPress Ctrl+C to stop")
        logger.info("View dashboard: python dashboard.py (in a separate terminal)")
        logger.info("=" * 80)
    
    def stop(self):
        """Stop the automation system"""
        logger.info("Stopping LinkedIn Automation System...")
        self.scheduler.shutdown()
        logger.info("✓ System stopped")


def main():
    """Main entry point"""
    try:
        # Check if config exists
        if not os.path.exists('config.json'):
            logger.error("=" * 80)
            logger.error("config.json not found!")
            logger.error("=" * 80)
            logger.error("\nPlease create config.json from config.json.example:")
            logger.error("  1. Copy config.json.example to config.json")
            logger.error("  2. Edit config.json and add your API keys")
            logger.error("\nFor help, see README.md")
            logger.error("=" * 80)
            sys.exit(1)
        
        # Run system checks
        logger.info("\n")
        if not run_system_checks():
            logger.error("\n⚠ System checks failed. Please fix the issues above before starting.")
            response = input("\nDo you want to continue anyway? (yes/no): ")
            if response.lower() != 'yes':
                logger.info("Exiting...")
                sys.exit(1)
        
        # Create and start automation system
        automation = LinkedInAutomation()
        automation.start()
        
        # Keep running
        try:
            while True:
                import time
                time.sleep(1)
        except (KeyboardInterrupt, SystemExit):
            logger.info("\n\nShutdown signal received...")
            automation.stop()
            logger.info("Goodbye! 👋")
            
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()