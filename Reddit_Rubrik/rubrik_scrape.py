"""
This script scrapes the entirety of r/rubrik to extract posts and comments with keywords associated
with "backup" and "security". The extracted texts are collected in rubrik_filtered_data.json.
"""

import requests
import time
import os
import json
from datetime import datetime

HEADERS = {"User-Agent": "academic-research-script/0.1"}

SUBREDDIT = "rubrik"
SLEEP_SECONDS = 2

# Keywords to filter for
BACKUP_KEYWORDS = ["backup", "backups", "restore", "recovery", "snapshot", "snapshots"]
SECURITY_KEYWORDS = ["security", "ransomware", "cyber", "threat", "breach", "immutable", "immutability", "zero trust"]
ALL_KEYWORDS = BACKUP_KEYWORDS + SECURITY_KEYWORDS

OUTPUT_DIR = "reddit_rubrik_outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def contains_keywords(text):
    """Check if text contains any of our keywords (case-insensitive)"""
    if not text:
        return False
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in ALL_KEYWORDS)

def get_all_posts(subreddit, sort="new", limit=1000):
    """
    Fetch as many posts as possible from a subreddit.
    sort = 'new' to extract posts by date posted.
    """
    url = f"https://www.reddit.com/r/{subreddit}/{sort}.json"
    all_posts = []
    after = None

    print(f"Fetching posts from r/{subreddit} (sorted by {sort})...")

    while len(all_posts) < limit:
        params = {"limit": 100}
        if after:
            params["after"] = after

        try:
            r = requests.get(url, headers=HEADERS, params=params, timeout=10)
            if r.status_code != 200:
                print(f"  Error {r.status_code}, stopping")
                break

            data = r.json()
            children = data.get("data", {}).get("children", [])

            if not children:
                break

            for child in children:
                post_data = child.get("data", {})
                all_posts.append({
                    "title": post_data.get("title", ""),
                    "selftext": post_data.get("selftext", ""),
                    "author": post_data.get("author", "[deleted]"),
                    "created_utc": post_data.get("created_utc", 0),
                    "permalink": post_data.get("permalink", "")
                })

            after = data.get("data", {}).get("after")
            if not after:
                break

            print(f"  Fetched {len(all_posts)} posts so far...", end="\r")
            time.sleep(SLEEP_SECONDS)

        except Exception as e:
            print(f"\n  Error: {e}")
            break

    print(f"\n  Total posts fetched: {len(all_posts)}")
    return all_posts

def get_all_comments_from_post(permalink):
    """Extract all comments from a single post"""
    url = f"https://www.reddit.com{permalink}.json?limit=1000&depth=10"

    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return []

        data = r.json()
        comments = []

        def process_comments(items):
            for item in items:
                if item.get("kind") == "t1":  # Comment
                    comment_data = item.get("data", {})
                    text = comment_data.get("body", "")
                    created = comment_data.get("created_utc", 0)

                    if text and text not in ["[deleted]", "[removed]"]:
                        comments.append({
                            "text": text,
                            "author": comment_data.get("author", "[deleted]"),
                            "created_utc": created,
                            "permalink": f"https://www.reddit.com{comment_data.get('permalink', '')}"
                        })

                    # Process replies recursively
                    replies = comment_data.get("replies")
                    if isinstance(replies, dict):
                        process_comments(replies.get("data", {}).get("children", []))

        # Process all comment trees
        if len(data) > 1:
            process_comments(data[1].get("data", {}).get("children", []))

        return comments

    except Exception as e:
        return []

# Main script
print(f"Extracting data from r/{SUBREDDIT}")
print(f"Started at: {datetime.now()}")
print("=" * 70)

# Get all posts
all_posts = get_all_posts(SUBREDDIT, sort="new", limit=1000)

# Get all comments from ALL posts
print(f"\nFetching comments from {len(all_posts)} posts...")
all_comments_raw = []

for i, post in enumerate(all_posts, 1):
    # Visualising posts being processed by printing text in terminal
    title_preview = post['title'][:60] + "..." if len(post['title']) > 60 else post['title']
    print(f"  [{i}/{len(all_posts)}] {title_preview}", end="")

    comments = get_all_comments_from_post(post["permalink"])

    all_comments_raw.extend(comments)
    print(f" - {len(comments)} comments")
    time.sleep(SLEEP_SECONDS)

print(f"\nTotal comments fetched: {len(all_comments_raw)}")

# Now filter posts and comments independently
print(f"\nFiltering posts and comments for keywords...")

filtered_posts = []
for post in all_posts:
    combined_text = f"{post['title']} {post['selftext']}"
    if contains_keywords(combined_text):
        filtered_posts.append(post)

filtered_comments = [c for c in all_comments_raw if contains_keywords(c['text'])]

print(f"  Posts with keywords: {len(filtered_posts)} (out of {len(all_posts)})")
print(f"  Comments with keywords: {len(filtered_comments)} (out of {len(all_comments_raw)})")

posts = filtered_posts
all_comments = filtered_comments

print(f"\nTotal comments fetched: {len(all_comments)}")

# Save everything
output = {
    "metadata": {
        "subreddit": SUBREDDIT,
        "total_posts": len(posts),
        "total_comments": len(all_comments),
        "filter_keywords": {
            "backup": BACKUP_KEYWORDS,
            "security": SECURITY_KEYWORDS
        }
    },
    "posts": posts,
    "comments": all_comments
}

output_file = os.path.join(OUTPUT_DIR, "rubrik_filtered_data1.json")
with open(output_file, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print("===== EXTRACTION COMPLETE =====")
print("=" * 70)
print(f"Total posts: {len(posts)}")
print(f"Total comments: {len(all_comments)}")
print(f"Output file: {output_file}")
print(f"Finished at: {datetime.now()}")