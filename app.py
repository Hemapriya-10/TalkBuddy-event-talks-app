import os
import re
import html
import requests
import feedparser
from flask import Flask, render_template, jsonify

app = Flask(__name__)

FEED_URL = "https://docs.cloud.google.com/feeds/bigquery-release-notes.xml"

def clean_html(raw_html):
    # Strip HTML tags
    cleanr = re.compile('<.*?>')
    cleantext = re.sub(cleanr, '', raw_html)
    # Unescape HTML entities
    cleantext = html.unescape(cleantext)
    # Remove excessive whitespace
    cleantext = re.sub(r'\s+', ' ', cleantext).strip()
    return cleantext

def parse_feed():
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        response = requests.get(FEED_URL, headers=headers, timeout=15)
        response.raise_for_status()
        
        feed = feedparser.parse(response.text)
        
        updates = []
        item_counter = 0
        for entry in feed.entries:
            date_str = entry.title  # e.g., "June 17, 2026"
            link = entry.link
            
            content_html = ""
            if 'content' in entry and len(entry.content) > 0:
                content_html = entry.content[0].value
            elif 'summary' in entry:
                content_html = entry.summary
                
            # Split the HTML content by <h3> headers to segment multiple updates in a single day
            parts = re.split(r'(<h3>.*?</h3>)', content_html)
            
            current_type = "Update"
            for part in parts:
                part_strip = part.strip()
                if not part_strip:
                    continue
                
                if part_strip.startswith("<h3>") and part_strip.endswith("</h3>"):
                    current_type = part_strip.replace("<h3>", "").replace("</h3>", "")
                else:
                    plain_text = clean_html(part_strip)
                    item_counter += 1
                    updates.append({
                        "id": f"update-{item_counter}",
                        "date": date_str,
                        "type": current_type,
                        "html_content": part_strip,
                        "plain_text": plain_text,
                        "link": link
                    })
                    
        return updates, None
    except Exception as e:
        return [], str(e)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/updates")
def get_updates():
    updates, error = parse_feed()
    if error:
        return jsonify({"success": False, "error": error}), 500
    return jsonify({"success": True, "updates": updates})

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
