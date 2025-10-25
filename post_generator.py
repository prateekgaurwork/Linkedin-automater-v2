import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime

import google.generativeai as genai

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PostGenerator:
    """Generates viral LinkedIn posts using AI"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_key = config['api_keys']['gemini_api_key']
        
        # Configure Gemini API
        genai.configure(api_key=self.api_key)
        
        # Use stable model
        try:
            self.model = genai.GenerativeModel('gemini-1.5-flash')
            logger.info("Using Gemini 1.5 Flash for post generation")
        except Exception:
            self.model = genai.GenerativeModel('gemini-pro')
            logger.info("Using Gemini Pro for post generation")
        
    def generate_post(self, article: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Generate a viral LinkedIn post from an article"""
        
        logger.info(f"Generating LinkedIn post for: {article['title'][:50]}...")
        
        prompt = f"""You are an elite LinkedIn growth strategist. Create a viral LinkedIn post from this AI article.

Article Title: {article['title']}
Article Content: {article['content'][:500]}
Source: {article['source']}
URL: {article['url']}
AI Scores: {json.dumps(article.get('ai_scores', {}), indent=2)}

Create a LinkedIn post that:
1. Starts with a scroll-stopping hook (2 lines max)
2. Explains why this matters NOW
3. Includes 3 key insights with specific details
4. Adds your personal take (contrarian/unique angle)
5. Ends with an engaging question
6. Uses 4 relevant hashtags
7. Is 1200-1500 characters total
8. Feels authentic and conversational (not robotic)

Format:
[Hook - must stop mid-scroll]

[Whitespace]

[Why this matters paragraph]

[Whitespace]

Key insight #1: [specific detail]

[Whitespace]

Key insight #2: [specific detail]

[Whitespace]

Key insight #3: [specific detail]

[Whitespace]

My take: [your unique perspective]

[Whitespace]

[Engaging question that requires thoughtful answers]

[Whitespace]

#AI #TechTrends #FutureOfWork #Innovation

IMPORTANT: Return ONLY a valid JSON object with no markdown formatting:

{{
  "post_text": "<the complete LinkedIn post>",
  "hook": "<just the hook line>",
  "engagement_question": "<just the question>",
  "hashtags": ["hashtag1", "hashtag2", "hashtag3", "hashtag4"],
  "target_audience": "<who should read this>",
  "estimated_engagement": "<high/medium/low>"
}}"""

        max_retries = 3
        for attempt in range(max_retries):
            try:
                # Generation config for better output
                generation_config = {
                    "temperature": 0.8,
                    "top_p": 0.9,
                    "top_k": 40,
                    "max_output_tokens": 2048,
                }
                
                response = self.model.generate_content(
                    prompt,
                    generation_config=generation_config
                )
                
                if not response.text:
                    logger.warning(f"Empty response (attempt {attempt + 1}/{max_retries})")
                    continue
                
                # Extract JSON from response
                response_text = response.text.strip()
                
                # Remove markdown code blocks if present
                if '```json' in response_text:
                    response_text = response_text.split('```json')[1].split('```')[0].strip()
                elif '```' in response_text:
                    parts = response_text.split('```')
                    if len(parts) >= 3:
                        response_text = parts[1].strip()
                        if response_text.startswith('json'):
                            response_text = response_text[4:].strip()
                
                post_data = json.loads(response_text)
                
                # Validate required fields
                required_fields = ['post_text', 'hook', 'engagement_question', 
                                 'hashtags', 'target_audience', 'estimated_engagement']
                
                if not all(field in post_data for field in required_fields):
                    logger.warning(f"Missing fields (attempt {attempt + 1}/{max_retries})")
                    continue
                
                # Validate post length (LinkedIn max is 3000 characters)
                post_text = post_data['post_text']
                if len(post_text) > 3000:
                    logger.warning(f"Post too long ({len(post_text)} chars), truncating...")
                    post_text = post_text[:2950] + "\n\n[Read more at source]"
                    post_data['post_text'] = post_text
                
                # Validate hashtags
                if not isinstance(post_data['hashtags'], list) or len(post_data['hashtags']) == 0:
                    post_data['hashtags'] = ['AI', 'TechTrends', 'Innovation', 'FutureOfWork']
                
                logger.info(f"✓ Generated post ({len(post_text)} characters)")
                logger.info(f"  Hook: {post_data['hook'][:50]}...")
                logger.info(f"  Target: {post_data['target_audience']}")
                logger.info(f"  Estimated Engagement: {post_data['estimated_engagement']}")
                
                return post_data
                
            except json.JSONDecodeError as e:
                logger.error(f"JSON parse error (attempt {attempt + 1}/{max_retries}): {str(e)}")
                if hasattr(response, 'text'):
                    logger.error(f"Response: {response.text[:300]}")
                if attempt < max_retries - 1:
                    import time
                    time.sleep(2)
                    continue
                    
            except Exception as e:
                logger.error(f"Error generating post (attempt {attempt + 1}/{max_retries}): {str(e)}")
                if attempt < max_retries - 1:
                    import time
                    time.sleep(2)
                    continue
        
        logger.error("Failed to generate post after all retries")
        return None
    
    def create_post_record(self, article: Dict[str, Any], generated_post: Dict[str, Any]) -> Dict[str, Any]:
        """Create a complete post record for storage"""
        
        return {
            'id': f"post_{int(datetime.now().timestamp())}",
            'created_at': datetime.now().isoformat(),
            'article': {
                'title': article['title'],
                'url': article['url'],
                'source': article['source'],
                'author': article.get('author', 'Unknown'),
                'published_at': article.get('published_at'),
                'ai_scores': article.get('ai_scores', {}),
                'final_score': article.get('final_score', 0)
            },
            'post': generated_post,
            'status': 'pending',
            'posted_at': None,
            'linkedin_post_id': None,
            'performance': {
                'impressions': 0,
                'reactions': 0,
                'comments': 0,
                'shares': 0,
                'clicks': 0,
                'engagement_rate': 0.0,
                'last_checked': None
            }
        }


def test_generator():
    """Test the post generator"""
    import os
    
    if not os.path.exists('config.json'):
        print("❌ config.json not found!")
        return
    
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Sample analyzed article
    test_article = {
        'source': 'techcrunch',
        'title': 'OpenAI Releases GPT-5: Revolutionary AI Model Changes Everything',
        'content': 'OpenAI has announced GPT-5, a groundbreaking AI model that represents a major leap forward in artificial intelligence capabilities. The new model demonstrates unprecedented reasoning abilities and can handle complex tasks that were previously impossible. Industry experts are calling it a game-changer for AI applications...',
        'url': 'https://example.com/gpt5',
        'author': 'Tech Reporter',
        'published_at': '2024-01-01T10:00:00',
        'final_score': 8.5,
        'ai_scores': {
            'viral_potential': 9,
            'engagement_value': 8,
            'career_relevance': 9,
            'timeliness': 10,
            'credibility': 8,
            'average_score': 8.8,
            'reasoning': 'Highly timely breaking news about major AI advancement from credible source'
        }
    }
    
    try:
        generator = PostGenerator(config)
        print("\n✓ Post Generator initialized")
        
        print("\nGenerating LinkedIn post...")
        post = generator.generate_post(test_article)
        
        if post:
            print(f"\n{'='*80}")
            print("Generated LinkedIn Post:")
            print(f"{'='*80}")
            print(post['post_text'])
            print(f"{'='*80}")
            print(f"\nPost Details:")
            print(f"  Length: {len(post['post_text'])} characters")
            print(f"  Hook: {post['hook']}")
            print(f"  Question: {post['engagement_question']}")
            print(f"  Hashtags: {', '.join(post['hashtags'])}")
            print(f"  Target Audience: {post['target_audience']}")
            print(f"  Estimated Engagement: {post['estimated_engagement']}")
            print(f"\n✓ Post generated successfully!")
        else:
            print("\n❌ Failed to generate post")
            
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    test_generator()