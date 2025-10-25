# LinkedIn Automation System - Complete Setup Guide

## 🚀 Quick Start Checklist

- [ ] Python 3.8+ installed
- [ ] All dependencies installed
- [ ] API keys obtained
- [ ] config.json configured
- [ ] System checks passed
- [ ] Test run successful

---

## 📋 Step-by-Step Setup

### Step 1: Install Python Dependencies

```bash
cd "Linkedin Post automation"
pip install -r requirements.txt
```

**Verify installation:**
```bash
python -c "import flask, requests, google.generativeai; print('✓ All packages installed')"
```

---

### Step 2: Get API Keys

#### 🔑 Google Gemini API Key (REQUIRED)

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Click "Create API Key"
3. Copy the API key
4. **Free tier:** 60 requests/minute

#### 🔑 LinkedIn API Access (REQUIRED)

**⚠️ Important:** LinkedIn API access is complex. Here are your options:

**Option A: Use LinkedIn's Official API (Recommended for production)**
1. Go to [LinkedIn Developers](https://developer.linkedin.com/)
2. Create a new app
3. Request "Marketing Developer Platform" access (may take days/weeks for approval)
4. Generate OAuth 2.0 access token with these scopes:
   - `w_member_social` (for posting)
   - `r_liteprofile` or `profile` (for profile access)
5. Get your LinkedIn User ID from your profile URL (e.g., `linkedin.com/in/yourname` → get ID from API)

**Option B: Use a Third-Party Service (Easier alternative)**
- Services like [Phantombuster](https://phantombuster.com/) or [Zapier](https://zapier.com/) can post to LinkedIn
- Modify `linkedin_publisher.py` to use their APIs instead

**Option C: Manual Posting (For testing)**
- System generates posts → you copy and paste manually
- Comment out auto-posting in `main.py`

#### 🔑 Reddit API (Optional but recommended)

1. Go to [Reddit Apps](https://www.reddit.com/prefs/apps)
2. Click "Create App" or "Create Another App"
3. Select "script" type
4. Copy client ID (under app name) and secret

#### 🔑 NewsAPI (Optional)

1. Sign up at [NewsAPI.org](https://newsapi.org/)
2. Get free API key (100 requests/day)

---

### Step 3: Configure config.json

```bash
cp config.json.example config.json
```

Edit `config.json`:

```json
{
  "api_keys": {
    "gemini_api_key": "AIzaSy...",  // ← Your Gemini API key
    "linkedin_access_token": "AQV...",  // ← Your LinkedIn token
    "linkedin_user_id": "abc123",  // ← Your LinkedIn user ID
    "reddit_client_id": "xyz...",  // ← Optional
    "reddit_client_secret": "abc...",  // ← Optional
    "newsapi_key": "123..."  // ← Optional
  },
  "scheduling": {
    "fetch_time": "09:00",  // When to fetch & analyze content
    "post_time": "11:00",   // When to publish to LinkedIn
    "tracking_interval_hours": 6
  },
  "scoring": {
    "min_score_threshold": 7.0,  // Only post articles scoring 7+ out of 10
    "max_articles_to_analyze": 50
  }
}
```

**⚠️ Important:** Never commit `config.json` to git!

---

### Step 4: Run System Checks

```bash
python utils.py
```

This will check:
- ✓ Configuration file validity
- ✓ All dependencies installed
- ✓ Data files initialized
- ✓ API connections working

**Expected output:**
```
================================================================================
RUNNING SYSTEM CHECKS
================================================================================

1. Checking configuration...
✓ Configuration validated successfully

2. Checking dependencies...
✓ All dependencies installed

3. Initializing data files...
Created posts.json
Created performance.json
✓ Initialized 2 data files

4. Testing API connections...
  ✓ Gemini API connection successful
  ✓ LinkedIn API connection successful

================================================================================
✓ ALL SYSTEM CHECKS PASSED
================================================================================
```

---

### Step 5: Test Individual Components

#### Test Content Fetcher
```bash
python content_fetcher.py
```

Should fetch articles from Reddit, RSS, and NewsAPI.

#### Test AI Analyzer
```bash
python ai_analyzer.py
```

Should analyze a test article and return scores.

#### Test Post Generator
```bash
python post_generator.py
```

Should generate a LinkedIn post.

#### Test LinkedIn Publisher
```bash
python linkedin_publisher.py
```

Should test connection (won't post unless you uncomment the test code).

---

### Step 6: Run the System

```bash
python main.py
```

**Expected output:**
```
================================================================================
LINKEDIN AUTOMATION SYSTEM STARTING
================================================================================
Testing LinkedIn API connection...
✓ LinkedIn API connection successful
✓ Scheduled: Fetch & Analyze at 09:00 daily
✓ Scheduled: Publish Post at 11:00 daily
✓ Scheduled: Track Performance every 6 hours
✓ Scheduled: Cleanup at midnight daily
================================================================================
✓ SYSTEM RUNNING
================================================================================

Scheduled Jobs:
  - Fetch and Analyze Content: Next run at 2024-01-20 09:00:00
  - Publish Daily Post: Next run at 2024-01-20 11:00:00
  - Track Performance: Next run at 2024-01-20 15:00:00
  - Cleanup Old Data: Next run at 2024-01-21 00:00:00

Press Ctrl+C to stop
View dashboard: python dashboard.py (in a separate terminal)
================================================================================
```

---

### Step 7: View Dashboard (Optional)

In a **separate terminal**:

```bash
python dashboard.py
```

Then open: http://localhost:5000

---

## 🔧 Troubleshooting

### Problem: "config.json not found"
**Solution:** Copy `config.json.example` to `config.json` and add your API keys

### Problem: "LinkedIn API connection failed"
**Solutions:**
1. Check access token hasn't expired (LinkedIn tokens expire after 60 days)
2. Verify you have correct permissions (`w_member_social`)
3. Ensure LinkedIn app is approved
4. Try using the `/userinfo` endpoint for testing

### Problem: "Gemini API error"
**Solutions:**
1. Check API key is valid
2. Verify you haven't hit rate limits (60 req/min)
3. Try using `gemini-pro` instead of `gemini-1.5-flash` in code

### Problem: "No content fetched"
**Solutions:**
1. Check Reddit API credentials
2. Verify RSS feeds are accessible
3. Check NewsAPI key and rate limits
4. Test internet connection

### Problem: "ImportError: No module named..."
**Solution:** 
```bash
pip install -r requirements.txt --upgrade
```

### Problem: Posts not appearing on LinkedIn
**Solutions:**
1. Check `posts.json` - verify post status is "posted"
2. Check `linkedin_automation.log` for errors
3. Verify LinkedIn API permissions
4. Check if post was rate-limited

---

## 🎯 Testing Before Production

### Test Content Fetch (doesn't post anything)
```python
# In Python console
from content_fetcher import ContentFetcher
import json

with open('config.json') as f:
    config = json.load(f)

fetcher = ContentFetcher(config)
content = fetcher.fetch_all_content()
print(f"Fetched {len(content)} articles")
```

### Test Full Pipeline Without Posting
Modify `main.py` temporarily:

```python
# Comment out this line in publish_daily_post():
# result = self.publisher.publish_post(post_text)

# Replace with:
print(f"Would post: {post_text[:100]}...")
return
```

---

## 📊 Expected Performance Timeline

| Day | What to Expect |
|-----|----------------|
| Day 1-7 | System learning, building posting history |
| Day 7-14 | 1K-5K impressions per post |
| Day 14-30 | 5K-10K impressions per post |
| Day 30+ | 10K+ impressions per post (if content quality is high) |

**Key Success Factors:**
- ✅ Consistent daily posting
- ✅ High AI scores (7+/10)
- ✅ Engaging with comments
- ✅ Sharing valuable insights

---

## 🔒 Security Best Practices

1. **Never commit sensitive files:**
   ```bash
   # Already in .gitignore
   config.json
   posts.json
   performance.json
   *.log
   ```

2. **Rotate access tokens regularly:**
   - LinkedIn: Every 60 days (or when they expire)
   - Gemini: Keep secure, regenerate if compromised

3. **Use environment variables in production:**
   ```bash
   export GEMINI_API_KEY="your_key"
   export LINKEDIN_ACCESS_TOKEN="your_token"
   python utils.py  # Will create config from env vars
   ```

4. **Monitor logs for suspicious activity:**
   ```bash
   tail -f linkedin_automation.log
   ```

---

## 🚀 Running in Production

### Option 1: Using screen (Linux/Mac)
```bash
screen -S linkedin
python main.py
# Press Ctrl+A then D to detach
# Reconnect: screen -r linkedin
```

### Option 2: Using systemd (Linux)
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
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable linkedin-automation
sudo systemctl start linkedin-automation
sudo systemctl status linkedin-automation
```

### Option 3: Using Docker
Create `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

Build and run:
```bash
docker build -t linkedin-automation .
docker run -d --name linkedin-bot linkedin-automation
```

---

## 📈 Monitoring and Maintenance

### Daily Checks
- ✅ Check dashboard for today's post
- ✅ Review engagement metrics
- ✅ Respond to comments

### Weekly Maintenance
- Review `linkedin_automation.log` for errors
- Check API quota usage
- Backup `posts.json` and `performance.json`

### Monthly Tasks
- Rotate LinkedIn access token
- Review best-performing posts
- Adjust scoring threshold if needed

---

## 🆘 Getting Help

1. **Check logs first:**
   ```bash
   tail -50 linkedin_automation.log
   ```

2. **Run system checks:**
   ```bash
   python utils.py
   ```

3. **Test individual components** (see Step 5 above)

4. **Common issues:**
   - API rate limits → Wait and retry
   - Token expired → Regenerate LinkedIn token
   - No content → Check source APIs
   - Posts not publishing → Verify LinkedIn permissions

---

## ✅ Pre-Flight Checklist

Before leaving it running:

- [ ] All system checks pass
- [ ] Test post generated successfully
- [ ] LinkedIn connection verified
- [ ] Dashboard accessible
- [ ] Logs are being written
- [ ] Scheduled jobs show correct times
- [ ] Data files created (posts.json, performance.json)
- [ ] Backup strategy in place

---

## 🎉 You're Ready!

Your LinkedIn automation system is now configured and ready to run 24/7. 

**What happens next:**
1. System runs silently in the background
2. At 9 AM: Fetches and analyzes 50 articles
3. At 11 AM: Posts the best article to LinkedIn
4. Every 6 hours: Tracks post performance
5. Midnight: Cleans up old data

**View results:** Open the dashboard at http://localhost:5000

Good luck with your LinkedIn growth! 🚀