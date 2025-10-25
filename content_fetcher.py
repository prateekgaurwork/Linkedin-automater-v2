import json
import logging
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

import praw
import feedparser
import requests
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContentFetcher:
    """Fetches AI-related content from multiple sources"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_keys = config['api_keys']
        self.sources = config['content_sources']
        self.timeout = 15  # Request timeout in seconds
        self.max_retries = 3
        
    def fetch_all_content(self) -> List[Dict[str, Any]]:
        """Fetch content from all sources"""
        logger.info("Starting content fetch from all sources...")
        
        all_content = []
        
        # Fetch from Reddit
        try:
            reddit_content = self._fetch_reddit()
            all_content.extend(reddit_content)
            logger.info(f"✓ Fetched {len(reddit_content)} articles from Reddit")
        except Exception as e:
            logger.error(f"✗ Reddit fetch failed: {str(e)}")
        
        # Fetch from RSS feeds
        try:
            rss_content = self._fetch_rss()
            all_content.extend(rss_content)
            logger.info(f"✓ Fetched {len(rss_content)} articles from RSS feeds")
        except Exception as e:
            logger.error(f"✗ RSS fetch failed: {str(e)}")
        
        # Fetch from NewsAPI
        try:
            newsapi_content = self._fetch_newsapi()
            all_content.extend(newsapi_content)
            logger.info(f"✓ Fetched {len(newsapi_content)} articles from NewsAPI")
        except Exception as e:
            logger.error(f"✗ NewsAPI fetch failed: {str(e)}")
        
        # Remove duplicates based on URL
        unique_content = self._deduplicate_content(all_content)
        
        logger.info(f"Total unique articles fetched: {len(unique_content)}")
        return unique_content
    
    def _fetch_reddit(self) -> List[Dict[str, Any]]:
        """Fetch content from Reddit with error handling"""
        content = []
        
        # Check if Reddit credentials are configured
        if not self.api_keys.get('reddit_client_id') or not self.api_keys.get('reddit_client_secret'):
            logger.warning("Reddit API credentials not configured, skipping Reddit fetch")
            return content
        
        # Skip if credentials are placeholders
        if (self.api_keys['reddit_client_id'].startswith('your_') or 
            self.api_keys['reddit_client_secret'].startswith('your_')):
            logger.warning("Reddit API credentials are placeholders, skipping Reddit fetch")
            return content
        
        try:
            reddit = praw.Reddit(
                client_id=self.api_keys['reddit_client_id'],
                client_secret=self.api_keys['reddit_client_secret'],
                user_agent='LinkedInAutomation/1.0 (by /u/yourname)'
            )
            
            # Test connection
            reddit.user.me()
            
        except praw.exceptions.ResponseException as e:
            logger.error(f"Reddit authentication failed: {str(e)}")
            return content
        except Exception as e:
            logger.error(f"Error initializing Reddit client: {str(e)}")
            return content
        
        for subreddit_name in self.sources.get('reddit_subreddits', []):
            try:
                logger.info(f"  Fetching from r/{subreddit_name}...")
                subreddit = reddit.subreddit(subreddit_name)
                
                fetched_count = 0
                for submission in subreddit.hot(limit=15):
                    # Skip stickied posts
                    if submission.stickied:
                        continue
                    
                    # Filter for AI-related content
                    if self._is_ai_related(submission.title):
                        # Extract content
                        content_text = ''
                        if submission.selftext:
                            content_text = self._clean_text(submission.selftext)[:500]
                        elif submission.url:
                            # Try to fetch content from URL if it's an article
                            content_text = self._extract_url_preview(submission.url)
                        
                        content.append({
                            'source': f'reddit_{subreddit_name}',
                            'title': self._clean_text(submission.title),
                            'content': content_text,
                            'url': submission.url if submission.url else f'https://reddit.com{submission.permalink}',
                            'author': str(submission.author) if submission.author else 'unknown',
                            'published_at': datetime.fromtimestamp(submission.created_utc).isoformat(),
                            'engagement_score': submission.score,
                            'comments_count': submission.num_comments,
                            'fetched_at': datetime.now().isoformat()
                        })
                        fetched_count += 1
                
                logger.info(f"    → {fetched_count} articles from r/{subreddit_name}")
                
                # Rate limiting
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error fetching from r/{subreddit_name}: {str(e)}")
                continue
        
        return content
    
    def _fetch_rss(self) -> List[Dict[str, Any]]:
        """Fetch content from RSS feeds with robust error handling"""
        content = []
        
        rss_feeds = self.sources.get('rss_feeds', [])
        if not rss_feeds:
            logger.warning("No RSS feeds configured")
            return content
        
        for feed_url in rss_feeds:
            try:
                logger.info(f"  Fetching RSS feed: {feed_url[:50]}...")
                
                # Parse feed with timeout
                feed = feedparser.parse(feed_url)
                
                # Check if feed was parsed successfully
                if feed.bozo:  # bozo bit indicates parsing issues
                    logger.warning(f"    ⚠ Feed parsing issues: {feed_url}")
                
                # Get feed title for source name
                feed_title = 'unknown'
                if hasattr(feed, 'feed') and hasattr(feed.feed, 'title'):
                    feed_title = feed.feed.get('title', 'unknown')
                
                source_name = self._clean_text(feed_title).replace(' ', '_').lower()
                
                fetched_count = 0
                for entry in feed.entries[:15]:  # Limit to 15 entries per feed
                    try:
                        # Safely get title
                        entry_title = getattr(entry, 'title', '')
                        if not entry_title:
                            continue
                        
                        # Filter for AI-related content
                        if self._is_ai_related(entry_title):
                            # Extract clean content - Fixed version
                            content_text = ''
                            
                            # Try summary first
                            if hasattr(entry, 'summary') and entry.summary:
                                try:
                                    content_text = BeautifulSoup(
                                        entry.summary, 
                                        'html.parser'
                                    ).get_text(strip=True)[:500]
                                except Exception as e:
                                    logger.debug(f"Failed to parse summary: {e}")
                            
                            # Fallback to description
                            if not content_text and hasattr(entry, 'description') and entry.description:
                                try:
                                    content_text = BeautifulSoup(
                                        entry.description, 
                                        'html.parser'
                                    ).get_text(strip=True)[:500]
                                except Exception as e:
                                    logger.debug(f"Failed to parse description: {e}")
                            
                            # Fallback to content
                            if not content_text and hasattr(entry, 'content'):
                                try:
                                    content_html = entry.content[0].value if isinstance(entry.content, list) else entry.content
                                    content_text = BeautifulSoup(
                                        content_html, 
                                        'html.parser'
                                    ).get_text(strip=True)[:500]
                                except Exception as e:
                                    logger.debug(f"Failed to parse content: {e}")
                            
                            # Clean the content text
                            content_text = self._clean_text(content_text)
                            
                            # Get published date
                            published_at = None
                            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                                try:
                                    published_at = datetime(*entry.published_parsed[:6]).isoformat()
                                except Exception:
                                    pass
                            
                            # If no published date, try updated date
                            if not published_at and hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                                try:
                                    published_at = datetime(*entry.updated_parsed[:6]).isoformat()
                                except Exception:
                                    pass
                            
                            # Default to current time if no date found
                            if not published_at:
                                published_at = datetime.now().isoformat()
                            
                            # Get link
                            entry_link = getattr(entry, 'link', '')
                            
                            # Get author
                            entry_author = 'Unknown'
                            if hasattr(entry, 'author') and entry.author:
                                entry_author = self._clean_text(entry.author)
                            
                            content.append({
                                'source': source_name,
                                'title': self._clean_text(entry_title),
                                'content': content_text,
                                'url': entry_link,
                                'author': entry_author,
                                'published_at': published_at,
                                'engagement_score': 0,
                                'comments_count': 0,
                                'fetched_at': datetime.now().isoformat()
                            })
                            fetched_count += 1
                    
                    except Exception as e:
                        logger.debug(f"Error processing RSS entry: {str(e)}")
                        continue
                
                logger.info(f"    → {fetched_count} articles from {source_name}")
                
                # Rate limiting
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error fetching RSS feed {feed_url}: {str(e)}")
                continue
        
        return content
    
    def _fetch_newsapi(self) -> List[Dict[str, Any]]:
        """Fetch content from NewsAPI with error handling"""
        content = []
        
        # Check if NewsAPI key is configured
        if not self.api_keys.get('newsapi_key'):
            logger.warning("NewsAPI key not configured, skipping NewsAPI fetch")
            return content
        
        # Skip if key is placeholder
        if self.api_keys['newsapi_key'].startswith('your_'):
            logger.warning("NewsAPI key is placeholder, skipping NewsAPI fetch")
            return content
        
        try:
            queries = [
                'artificial intelligence',
                'machine learning',
                'ChatGPT OpenAI',
                'AI technology'
            ]
            
            for query in queries:
                try:
                    logger.info(f"  Searching NewsAPI for: {query}")
                    
                    url = 'https://newsapi.org/v2/everything'
                    params = {
                        'q': query,
                        'language': 'en',
                        'sortBy': 'publishedAt',
                        'pageSize': 10,
                        'apiKey': self.api_keys['newsapi_key']
                    }
                    
                    response = requests.get(
                        url, 
                        params=params, 
                        timeout=self.timeout
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        fetched_count = 0
                        for article in data.get('articles', []):
                            # Skip articles without title or URL
                            if not article.get('title') or not article.get('url'):
                                continue
                            
                            # Skip removed articles
                            if '[Removed]' in article.get('title', ''):
                                continue
                            
                            content.append({
                                'source': 'newsapi',
                                'title': self._clean_text(article['title']),
                                'content': self._clean_text(article.get('description', ''))[:500],
                                'url': article['url'],
                                'author': self._clean_text(article.get('author', 'Unknown')),
                                'published_at': article.get('publishedAt'),
                                'engagement_score': 0,
                                'comments_count': 0,
                                'fetched_at': datetime.now().isoformat()
                            })
                            fetched_count += 1
                        
                        logger.info(f"    → {fetched_count} articles for '{query}'")
                    
                    elif response.status_code == 426:
                        logger.error("NewsAPI: Upgrade required (free tier exhausted)")
                        break
                    elif response.status_code == 429:
                        logger.error("NewsAPI: Rate limit exceeded")
                        break
                    else:
                        logger.error(f"NewsAPI error: {response.status_code}")
                    
                    # Rate limiting between queries
                    time.sleep(2)
                    
                except requests.exceptions.Timeout:
                    logger.error(f"NewsAPI timeout for query: {query}")
                    continue
                except requests.exceptions.RequestException as e:
                    logger.error(f"NewsAPI request error for query '{query}': {str(e)}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error fetching from NewsAPI: {str(e)}")
        
        return content
    
    def _is_ai_related(self, text: str) -> bool:
        """Check if content is AI-related"""
        if not text:
            return False
        
        ai_keywords = [
            'ai', 'artificial intelligence', 'machine learning', 'deep learning',
            'neural network', 'chatgpt', 'openai', 'llm', 'gpt', 'automation',
            'robotics', 'computer vision', 'nlp', 'natural language',
            'claude', 'gemini', 'bard', 'copilot', 'transformer',
            'generative ai', 'large language model', 'diffusion', 'stable diffusion'
        ]
        
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in ai_keywords)
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ''
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        # Remove common HTML entities that might have been missed
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")
        
        return text.strip()
    
    def _extract_url_preview(self, url: str) -> str:
        """Try to extract a preview from a URL"""
        try:
            response = requests.get(
                url, 
                timeout=5,
                headers={'User-Agent': 'Mozilla/5.0'}
            )
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Try to get meta description
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                if meta_desc and meta_desc.get('content'):
                    return self._clean_text(meta_desc['content'])[:500]
                
                # Fallback to first paragraph
                paragraphs = soup.find_all('p')
                for p in paragraphs:
                    text = p.get_text(strip=True)
                    if len(text) > 100:
                        return self._clean_text(text)[:500]
        
        except Exception:
            pass
        
        return ''
    
    def _deduplicate_content(self, content_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate articles based on URL"""
        seen_urls = set()
        unique_content = []
        
        for article in content_list:
            url = article.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_content.append(article)
        
        duplicates_removed = len(content_list) - len(unique_content)
        if duplicates_removed > 0:
            logger.info(f"Removed {duplicates_removed} duplicate articles")
        
        return unique_content


def test_fetcher():
    """Test the content fetcher"""
    import os
    
    if not os.path.exists('config.json'):
        print("❌ config.json not found!")
        return
    
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    try:
        fetcher = ContentFetcher(config)
        print("\n✓ Content Fetcher initialized")
        
        print("\nFetching content from all sources...")
        print("=" * 80)
        
        content = fetcher.fetch_all_content()
        
        print("\n" + "=" * 80)
        print(f"✓ Fetched {len(content)} total articles\n")
        
        if content:
            print("Sample articles:")
            for i, article in enumerate(content[:5], 1):
                print(f"\n{i}. {article['title'][:70]}...")
                print(f"   Source: {article['source']}")
                print(f"   URL: {article['url'][:60]}...")
                print(f"   Content preview: {article['content'][:100]}...")
        else:
            print("⚠ No content fetched. Check your API credentials and internet connection.")
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    test_fetcher()