# LinkedIn Content Automation System

A simple, self-contained Python application that automatically fetches AI news, analyzes it with Google Gemini API, and posts to LinkedIn daily. No database, Redis, or Docker required!

## 🚀 Features

- **Automated Content Fetching**: Scrapes AI news from Reddit, RSS feeds, and NewsAPI daily at 9 AM
- **AI-Powered Analysis**: Uses Google Gemini API to score 50 articles on 5 dimensions (1-10 scale)
- **Smart Selection**: Automatically selects best article with score > 7
- **Viral Post Generation**: Creates engaging LinkedIn posts with AI
- **Auto-Posting**: Publishes to LinkedIn at 11 AM daily
- **Performance Tracking**: Monitors engagement 4 times in 24 hours
- **Simple Dashboard**: Flask web interface to view stats and history
- **JSON Storage**: All data stored in simple JSON files (no database)

## 📋 Requirements

- Python 3.8+
- LinkedIn Developer Account (for API access)
- Google Gemini API Key
- Reddit API Credentials (optional)
- NewsAPI Key (optional)

## ⚡ Quick Start (< 10 minutes)

### 1. Install Dependencies

```bash
cd linkedin_automation
pip install -r requirements.txt
```

### 2. Configure API Keys

```bash
cp config.json.example config.json
```

Edit `config.json` and add your API keys:

```json
{
  "api_keys": {
    "gemini_api_key": "YOUR_GEMINI_API_KEY",
    "linkedin_access_token": "YOUR_LINKEDIN_TOKEN",
    "linkedin_user_id": "YOUR_LINKEDIN_USER_ID",
    "reddit_client_id": "YOUR_REDDIT_CLIENT_ID",
    "reddit_client_secret": "YOUR_REDDIT_SECRET",
    "newsapi_key": "YOUR_NEWSAPI_KEY"
  }
}
```

### 3. Run the System

```bash
python main.py
```

That's it! The system is now running 24/7.

### 4. View Dashboard (Optional)

In a separate terminal:

```bash
python dashboard.py
```

Open http://localhost:5000 in your browser.

## 🔑 Getting API Keys

### Google Gemini API
1. Go to https://makersuite.google.com/app/apikey
2. Create a new API key
3. Copy and paste into `config.json`

### LinkedIn API
1. Create an app at https://developer.linkedin.com/
2. Request access to LinkedIn Marketing Developer Platform
3. Generate OAuth 2.0 credentials
4. Obtain access token with scopes: `w_member_social`, `r_liteprofile`
5. Get your LinkedIn User ID from profile URL

### Reddit API (Optional)
1. Go to https://www.reddit.com/prefs/apps
2. Create an app (script type)
3. Copy client ID and secret

### NewsAPI (Optional)
1. Sign up at https://newsapi.org/
2. Get your free API key

## 📁 Project Structure

```
linkedin_automation/
├── main.py                  # Main entry point with APScheduler
├── content_fetcher.py       # Fetch from Reddit, RSS, NewsAPI
├── ai_analyzer.py           # Gemini API integration
├── post_generator.py        # Generate LinkedIn posts
├── linkedin_publisher.py    # Post to LinkedIn API
├── performance_tracker.py   # Track engagement
├── data_manager.py          # JSON file management
├── dashboard.py             # Flask web interface
├── config.json              # Configuration (create from .example)
├── posts.json               # Posted content history (auto-created)
├── performance.json         # Engagement metrics (auto-created)
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

## 🕐 Scheduling

The system runs these jobs automatically:

- **9:00 AM**: Fetch and analyze 50 articles from all sources
- **11:00 AM**: Post best article to LinkedIn
- **Every 6 hours**: Track post performance
- **Midnight**: Clean up old data (90+ days)

## 📊 Dashboard Features

Access the dashboard at http://localhost:5000

- **Overview**: Today's post and key metrics
- **Recent Posts**: Last 30 posts with performance data
- **Best Posts**: Top 5 performing posts
- **API Endpoints**:
  - `/api/stats` - Performance statistics
  - `/api/posts` - All posts data
  - `/api/today` - Today's post

## 🎯 Content Sources

### Reddit Subreddits
- r/artificial
- r/MachineLearning
- r/ChatGPT
- r/OpenAI
- r/Futurology
- r/singularity

### RSS Feeds
- TechCrunch AI
- VentureBeat AI
- MIT Technology Review

### NewsAPI
- AI-related news articles
- Technology trends
- Machine learning updates

## 📈 AI Scoring System

Each article is scored on 5 dimensions (1-10):

1. **Viral Potential**: Likelihood of getting 10K+ impressions
2. **Engagement Value**: Will people comment and share?
3. **Career Relevance**: Does this help someone's job/business?
4. **Timeliness**: Is this breaking news or trending NOW?
5. **Credibility**: Is the source trustworthy?

Articles with average score > 7 are selected for posting.

## 🔧 Configuration Options

Edit `config.json` to customize:

```json
{
  "scheduling": {
    "fetch_time": "09:00",           // When to fetch content
    "post_time": "11:00",            // When to post to LinkedIn
    "tracking_interval_hours": 6     // How often to track performance
  },
  "scoring": {
    "min_score_threshold": 7.0,      // Minimum score to post
    "max_articles_to_analyze": 50    // Max articles to analyze
  },
  "flask": {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": false
  }
}
```

## 🛠️ Troubleshooting

### System not posting
- Check LinkedIn API credentials in `config.json`
- Verify access token hasn't expired
- Check `linkedin_automation.log` for errors

### No content being fetched
- Verify Reddit/NewsAPI credentials
- Check internet connection
- Review logs for API errors

### Dashboard not loading
- Ensure Flask is running: `python dashboard.py`
- Check port 5000 is not in use
- Verify `posts.json` and `performance.json` exist

### Performance tracking fails
- LinkedIn API may have rate limits
- Check access token permissions
- Review API response in logs

## 📝 Data Files

### posts.json
Stores all posted content:

```json
{
  "posts": [
    {
      "id": "post_1234567890",
      "created_at": "2024-01-01T09:00:00",
      "article": {...},
      "post": {...},
      "status": "posted",
      "performance": {...}
    }
  ]
}
```

### performance.json
Stores performance metrics:

```json
{
  "summary": {
    "total_impressions": 50000,
    "avg_engagement_rate": 3.5,
    ...
  },
  "best_performing_posts": [...]
}
```

## 🚦 Running in Production

### Using screen (Linux/Mac)
```bash
screen -S linkedin
python main.py
# Press Ctrl+A then D to detach
# screen -r linkedin to reattach
```

### Using nohup
```bash
nohup python main.py > output.log 2>&1 &
```

### As a systemd service (Linux)
Create `/etc/systemd/system/linkedin-automation.service`:

```ini
[Unit]
Description=LinkedIn Automation System
After=network.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/path/to/linkedin_automation
ExecStart=/usr/bin/python3 main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Then:

```bash
sudo systemctl enable linkedin-automation
sudo systemctl start linkedin-automation
```

## 📊 Expected Performance

Within 30 days of consistent posting:

- 10K+ impressions per post average
- 3%+ engagement rate consistently
- 100+ reactions per post
- 20+ comments per post
- Growing profile views and connections

## 🔒 Security Notes

- Never commit `config.json` with real API keys
- Keep access tokens secure and rotate regularly
- Use environment variables for sensitive data in production
- Monitor API usage to avoid rate limits

## 🐛 Debugging

Enable debug logging:

```python
logging.basicConfig(level=logging.DEBUG)
```

Check logs:

```bash
tail -f linkedin_automation.log
```

Test individual components:

```bash
python content_fetcher.py
python ai_analyzer.py
python linkedin_publisher.py
```

## 📞 Support

For issues:

1. Check `linkedin_automation.log` for errors
2. Verify all API credentials are correct
3. Test each component individually
4. Review LinkedIn API documentation

## 📄 License

MIT License - feel free to use and modify!

## 🎉 Success Tips

- **Quality over quantity**: The AI scoring ensures only high-quality content is posted
- **Consistency is key**: Let the system run for 30+ days to see results
- **Monitor performance**: Check dashboard weekly to track progress
- **Engage with comments**: Respond to comments manually for better engagement
- **Adjust timing**: Experiment with posting times in `config.json`

Ready to become a LinkedIn thought leader? Start the system and watch your profile grow! 🚀