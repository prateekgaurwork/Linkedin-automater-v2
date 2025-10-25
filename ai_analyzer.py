import json
import logging
import time
from typing import List, Dict, Any, Optional

import google.generativeai as genai

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIAnalyzer:
    """Analyzes content using Google Gemini API"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_key = config['api_keys']['gemini_api_key']
        self.min_score = config['scoring']['min_score_threshold']
        self.max_articles = config['scoring']['max_articles_to_analyze']
        
        # Configure Gemini API
        genai.configure(api_key=self.api_key)
        
        # Use stable model version - prefer gemini-2.5-pro for speed
        # or gemini-1.5-pro for better quality
        try:
            self.model = genai.GenerativeModel('gemini-2.5-pro')
            logger.info("Using Gemini 1.5 Flash model")
        except Exception as e:
            logger.warning(f"Could not load gemini-2.5-pro: {e}")
            try:
                self.model = genai.GenerativeModel('gemini-pro')
                logger.info("Falling back to Gemini Pro model")
            except Exception as e2:
                logger.error(f"Could not load any Gemini model: {e2}")
                raise
        
        self.max_retries = 3
        self.retry_delay = 2
        
    def analyze_content(self, content_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze content and return scored articles"""
        logger.info(f"Analyzing up to {self.max_articles} articles...")
        
        analyzed_content = []
        
        # Limit to max articles
        content_to_analyze = content_list[:self.max_articles]
        
        for i, article in enumerate(content_to_analyze, 1):
            try:
                logger.info(f"Analyzing article {i}/{len(content_to_analyze)}: {article['title'][:50]}...")
                
                scores = self._analyze_article(article)
                
                if scores:
                    article['ai_scores'] = scores
                    article['final_score'] = scores['average_score']
                    analyzed_content.append(article)
                    
                    logger.info(f"  Score: {scores['average_score']:.1f}/10")
                else:
                    logger.warning(f"  Failed to analyze article")
                
                # Rate limiting - be gentle with API
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error analyzing article: {str(e)}")
                continue
        
        # Filter by minimum score
        qualified_content = [
            article for article in analyzed_content 
            if article['final_score'] >= self.min_score
        ]
        
        logger.info(f"Analyzed {len(analyzed_content)} articles, {len(qualified_content)} passed threshold")
        
        return sorted(qualified_content, key=lambda x: x['final_score'], reverse=True)
    
    def _analyze_article(self, article: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Analyze a single article using Gemini API with retry logic"""
        
        prompt = f"""Analyze this AI-related article for LinkedIn posting potential. Rate each dimension from 1-10.

Title: {article['title']}
Content: {article['content'][:500]}
Source: {article['source']}
URL: {article['url']}

Rate these 5 dimensions (1-10):
1. VIRAL POTENTIAL: How likely is this to get 10K+ impressions?
2. ENGAGEMENT VALUE: Will this make people comment and share?
3. CAREER RELEVANCE: Does this help someone's job/business?
4. TIMELINESS: Is this breaking news or trending RIGHT NOW?
5. CREDIBILITY: Is the source trustworthy and information accurate?

IMPORTANT: Return ONLY a valid JSON object, no markdown formatting, no explanatory text.

{{
  "viral_potential": <number 1-10>,
  "engagement_value": <number 1-10>,
  "career_relevance": <number 1-10>,
  "timeliness": <number 1-10>,
  "credibility": <number 1-10>,
  "reasoning": "<brief explanation in 1-2 sentences>"
}}"""

        for attempt in range(self.max_retries):
            try:
                # Add generation config for better JSON output
                generation_config = {
                    "temperature": 0.7,
                    "top_p": 0.8,
                    "top_k": 40,
                    "max_output_tokens": 500,
                }
                
                response = self.model.generate_content(
                    prompt,
                    generation_config=generation_config
                )
                
                if not response.text:
                    logger.warning(f"Empty response from Gemini (attempt {attempt + 1}/{self.max_retries})")
                    if attempt < self.max_retries - 1:
                        time.sleep(self.retry_delay * (attempt + 1))
                        continue
                    return None
                
                # Extract JSON from response
                response_text = response.text.strip()
                
                # Remove markdown code blocks if present
                if '```json' in response_text:
                    response_text = response_text.split('```json')[1].split('```')[0].strip()
                elif '```' in response_text:
                    response_text = response_text.split('```')[1].split('```')[0].strip()
                
                # Try to parse JSON
                scores_data = json.loads(response_text)
                
                # Validate required fields
                required_fields = ['viral_potential', 'engagement_value', 'career_relevance', 
                                 'timeliness', 'credibility']
                
                if not all(field in scores_data for field in required_fields):
                    logger.warning(f"Missing required fields in response (attempt {attempt + 1}/{self.max_retries})")
                    if attempt < self.max_retries - 1:
                        time.sleep(self.retry_delay * (attempt + 1))
                        continue
                    return None
                
                # Validate score ranges
                for field in required_fields:
                    if not isinstance(scores_data[field], (int, float)) or not (1 <= scores_data[field] <= 10):
                        logger.warning(f"Invalid score for {field}: {scores_data[field]}")
                        if attempt < self.max_retries - 1:
                            time.sleep(self.retry_delay * (attempt + 1))
                            continue
                        return None
                
                # Calculate average score
                score_values = [
                    scores_data['viral_potential'],
                    scores_data['engagement_value'],
                    scores_data['career_relevance'],
                    scores_data['timeliness'],
                    scores_data['credibility']
                ]
                
                average_score = sum(score_values) / len(score_values)
                
                return {
                    'viral_potential': float(scores_data['viral_potential']),
                    'engagement_value': float(scores_data['engagement_value']),
                    'career_relevance': float(scores_data['career_relevance']),
                    'timeliness': float(scores_data['timeliness']),
                    'credibility': float(scores_data['credibility']),
                    'average_score': round(average_score, 1),
                    'reasoning': scores_data.get('reasoning', '')
                }
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response (attempt {attempt + 1}/{self.max_retries}): {str(e)}")
                if hasattr(response, 'text'):
                    logger.error(f"Response text: {response.text[:300]}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                    
            except Exception as e:
                logger.error(f"Error in Gemini API call (attempt {attempt + 1}/{self.max_retries}): {str(e)}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
        
        return None
    
    def select_best_article(self, analyzed_content: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Select the best article from analyzed content"""
        
        if not analyzed_content:
            logger.warning("No articles available for selection")
            return None
        
        # Already sorted by score in analyze_content
        best_article = analyzed_content[0]
        
        logger.info(f"Selected best article: {best_article['title']}")
        logger.info(f"  Score: {best_article['final_score']:.1f}/10")
        logger.info(f"  Source: {best_article['source']}")
        logger.info(f"  Reasoning: {best_article['ai_scores']['reasoning'][:100]}...")
        
        return best_article


def test_analyzer():
    """Test the AI analyzer"""
    import os
    
    if not os.path.exists('config.json'):
        print("❌ config.json not found!")
        return
    
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Sample article for testing
    test_article = {
        'source': 'test',
        'title': 'OpenAI Releases GPT-5: Revolutionary AI Model Changes Everything',
        'content': 'OpenAI has announced GPT-5, a groundbreaking AI model that represents a major leap forward in artificial intelligence capabilities. The new model shows unprecedented reasoning abilities and can handle complex multi-step problems that previous models struggled with...',
        'url': 'https://example.com/gpt5',
        'author': 'Tech Reporter',
        'published_at': '2024-01-01T10:00:00',
        'engagement_score': 1000,
        'comments_count': 250
    }
    
    try:
        analyzer = AIAnalyzer(config)
        print("\n✓ AI Analyzer initialized successfully")
        
        print("\nAnalyzing test article...")
        analyzed = analyzer.analyze_content([test_article])
        
        if analyzed:
            print(f"\n✓ Analysis Results:")
            print(f"Title: {analyzed[0]['title']}")
            print(f"Final Score: {analyzed[0]['final_score']:.1f}/10")
            print(f"\nDetailed Scores:")
            for key, value in analyzed[0]['ai_scores'].items():
                if key != 'reasoning':
                    print(f"  {key}: {value}")
            print(f"\nReasoning: {analyzed[0]['ai_scores']['reasoning']}")
        else:
            print("\n❌ Failed to analyze article")
            
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    test_analyzer()