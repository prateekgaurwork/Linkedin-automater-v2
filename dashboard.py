#!/usr/bin/env python3
"""
Simple Flask dashboard for LinkedIn Automation System
"""

import json
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template_string, jsonify

from data_manager import DataManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
data_manager = DataManager()


# HTML Template
DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>LinkedIn Automation Dashboard</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f5;
            padding: 20px;
        }
        .container { max-width: 1200px; margin: 0 auto; }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 20px;
        }
        .header h1 { font-size: 32px; margin-bottom: 10px; }
        .header p { opacity: 0.9; }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .stat-card h3 {
            color: #666;
            font-size: 14px;
            text-transform: uppercase;
            margin-bottom: 10px;
        }
        .stat-card .value {
            font-size: 32px;
            font-weight: bold;
            color: #333;
        }
        .stat-card .label {
            color: #999;
            font-size: 12px;
            margin-top: 5px;
        }
        .section {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        .section h2 {
            margin-bottom: 20px;
            color: #333;
        }
        .post-card {
            border: 1px solid #eee;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 15px;
        }
        .post-card h4 {
            color: #333;
            margin-bottom: 10px;
        }
        .post-card .meta {
            color: #999;
            font-size: 14px;
            margin-bottom: 10px;
        }
        .post-card .score {
            display: inline-block;
            background: #667eea;
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 14px;
            font-weight: bold;
        }
        .status {
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
        }
        .status.posted { background: #10b981; color: white; }
        .status.pending { background: #f59e0b; color: white; }
        .status.failed { background: #ef4444; color: white; }
        .refresh-btn {
            background: #667eea;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 14px;
        }
        .refresh-btn:hover { background: #5568d3; }
        .footer {
            text-align: center;
            color: #999;
            margin-top: 40px;
            padding: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 LinkedIn Automation Dashboard</h1>
            <p>AI-powered content automation system • Last updated: {{ last_updated }}</p>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <h3>Total Posts</h3>
                <div class="value">{{ summary.total_posts }}</div>
                <div class="label">Last 30 days</div>
            </div>
            <div class="stat-card">
                <h3>Avg Impressions</h3>
                <div class="value">{{ summary.avg_impressions }}</div>
                <div class="label">Per post</div>
            </div>
            <div class="stat-card">
                <h3>Engagement Rate</h3>
                <div class="value">{{ summary.avg_engagement_rate }}%</div>
                <div class="label">Average</div>
            </div>
            <div class="stat-card">
                <h3>Total Reactions</h3>
                <div class="value">{{ summary.total_reactions }}</div>
                <div class="label">All posts</div>
            </div>
        </div>

        {% if today_post %}
        <div class="section">
            <h2>📅 Today's Post</h2>
            <div class="post-card">
                <h4>{{ today_post.article.title }}</h4>
                <div class="meta">
                    Source: {{ today_post.article.source }} • 
                    Score: {{ today_post.article.ai_scores.average_score }}/10 •
                    <span class="status {{ today_post.status }}">{{ today_post.status }}</span>
                </div>
                {% if today_post.status == 'posted' %}
                <div class="meta">
                    Posted at: {{ today_post.posted_at }} •
                    Impressions: {{ today_post.performance.impressions }} •
                    Engagement: {{ today_post.performance.engagement_rate }}%
                </div>
                {% endif %}
                <details>
                    <summary style="cursor: pointer; color: #667eea; margin-top: 10px;">View Post Text</summary>
                    <pre style="white-space: pre-wrap; margin-top: 10px; color: #666;">{{ today_post.post.post_text }}</pre>
                </details>
            </div>
        </div>
        {% endif %}

        <div class="section">
            <h2>📊 Recent Posts</h2>
            <button class="refresh-btn" onclick="location.reload()">Refresh Data</button>
            {% for post in recent_posts[:10] %}
            <div class="post-card">
                <h4>{{ post.article.title }}</h4>
                <div class="meta">
                    {{ post.created_at[:10] }} • 
                    Source: {{ post.article.source }} • 
                    Score: {{ post.article.ai_scores.average_score }}/10 •
                    <span class="status {{ post.status }}">{{ post.status }}</span>
                </div>
                {% if post.status == 'posted' %}
                <div class="meta">
                    Impressions: {{ post.performance.impressions }} • 
                    Reactions: {{ post.performance.reactions }} • 
                    Comments: {{ post.performance.comments }} • 
                    Engagement: {{ post.performance.engagement_rate }}%
                </div>
                {% endif %}
            </div>
            {% endfor %}
        </div>

        {% if best_posts %}
        <div class="section">
            <h2>🏆 Best Performing Posts</h2>
            {% for post in best_posts %}
            <div class="post-card">
                <h4>{{ post.title }}</h4>
                <div class="meta">
                    Posted: {{ post.posted_at[:10] }} • 
                    Impressions: {{ post.impressions }} • 
                    Engagement: {{ post.engagement_rate }}%
                </div>
            </div>
            {% endfor %}
        </div>
        {% endif %}

        <div class="footer">
            <p>LinkedIn Automation System v1.0 • Running 24/7</p>
            <p style="margin-top: 10px;">
                <a href="/api/stats" style="color: #667eea;">API Stats</a> • 
                <a href="/api/posts" style="color: #667eea;">All Posts JSON</a>
            </p>
        </div>
    </div>

    <script>
        // Auto-refresh every 5 minutes
        setTimeout(() => location.reload(), 300000);
    </script>
</body>
</html>
"""


@app.route('/')
def dashboard():
    """Main dashboard page"""
    try:
        # Get today's post
        today_post = data_manager.get_today_post()
        
        # Get recent posts
        recent_posts = data_manager.get_recent_posts(days=30)
        
        # Get performance summary
        with open('performance.json', 'r') as f:
            perf_data = json.load(f)
        
        summary = perf_data.get('summary', {})
        best_posts = perf_data.get('best_performing_posts', [])
        
        return render_template_string(
            DASHBOARD_TEMPLATE,
            today_post=today_post,
            recent_posts=recent_posts,
            summary=summary,
            best_posts=best_posts,
            last_updated=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )
        
    except Exception as e:
        logger.error(f"Dashboard error: {str(e)}")
        return f"<h1>Error loading dashboard</h1><p>{str(e)}</p>", 500


@app.route('/api/stats')
def api_stats():
    """API endpoint for statistics"""
    try:
        with open('performance.json', 'r') as f:
            perf_data = json.load(f)
        
        return jsonify(perf_data)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/posts')
def api_posts():
    """API endpoint for all posts"""
    try:
        with open('posts.json', 'r') as f:
            posts_data = json.load(f)
        
        return jsonify(posts_data)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/today')
def api_today():
    """API endpoint for today's post"""
    try:
        today_post = data_manager.get_today_post()
        
        if today_post:
            return jsonify(today_post)
        else:
            return jsonify({"message": "No post for today"}), 404
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def run_dashboard(host='0.0.0.0', port=5000, debug=False):
    """Run the Flask dashboard"""
    logger.info(f"Starting dashboard on http://{host}:{port}")
    app.run(host=host, port=port, debug=debug)


if __name__ == '__main__':
    import json
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    flask_config = config.get('flask', {})
    run_dashboard(
        host=flask_config.get('host', '0.0.0.0'),
        port=flask_config.get('port', 5000),
        debug=flask_config.get('debug', False)
    )