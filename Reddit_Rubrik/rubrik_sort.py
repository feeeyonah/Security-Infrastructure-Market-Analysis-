"""
Sorts posts, comments from rubrik_filtered_data.json into two json files: backup_data and security_data.
"""

import json
import os

INPUT_FILE = "reddit_rubrik_outputs/rubrik_filtered_data.json"
OUTPUT_DIR = "reddit_rubrik_outputs"

BACKUP_KEYWORDS = ["backup", "backups", "restore", "recovery", "snapshot", "snapshots"]
SECURITY_KEYWORDS = ["security", "ransomware", "cyber", "threat", "breach", "immutable", "immutability", "zero trust"]

def count_keywords(text, keyword_list):
    """Count how many times keywords appear in text (case-insensitive)"""
    if not text:
        return 0
    text_lower = text.lower()
    count = 0
    for keyword in keyword_list:
        count += text_lower.count(keyword)
    return count

def categorize_item(text):
    """
    Categorize text as 'backup', 'security' based on whichever keyword appears more. Categorised as 'both' if
    counts are equal.
    Returns: ('backup', backup_count, security_count) or ('security', ...) or ('both', ...)
    """
    backup_count = count_keywords(text, BACKUP_KEYWORDS)
    security_count = count_keywords(text, SECURITY_KEYWORDS)

    if backup_count > security_count:
        return ('backup', backup_count, security_count)
    elif security_count > backup_count:
        return ('security', backup_count, security_count)
    else:
        # Equal counts (including both 0) - classify as 'both'
        return ('both', backup_count, security_count)

# Main
print("Loading filtered data...")
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

posts = data.get("posts", [])
comments = data.get("comments", [])

print(f"Loaded {len(posts)} posts and {len(comments)} comments")

# Categorize posts
backup_posts = []
security_posts = []
both_posts = []

print("\nCategorizing posts...")
for post in posts:
    text = f"{post['title']} {post['selftext']}"
    category, backup_count, security_count = categorize_item(text)

    # Add counts to the post
    post['backup_mentions'] = backup_count
    post['security_mentions'] = security_count
    post['category'] = category

    if category == 'backup':
        backup_posts.append(post)
    elif category == 'security':
        security_posts.append(post)
    else:
        both_posts.append(post)

# Categorize comments
backup_comments = []
security_comments = []
both_comments = []

print("Categorizing comments...")
for comment in comments:
    category, backup_count, security_count = categorize_item(comment['text'])

    # Add counts to the comment
    comment['backup_mentions'] = backup_count
    comment['security_mentions'] = security_count
    comment['category'] = category

    if category == 'backup':
        backup_comments.append(comment)
    elif category == 'security':
        security_comments.append(comment)
    else:
        both_comments.append(comment)

print("\nSaving sorted data...")

# Backup data
backup_data = {
    "metadata": {
        "category": "backup",
        "sorted_at": data["metadata"]["extracted_at"],
        "total_posts": len(backup_posts),
        "total_comments": len(backup_comments),
        "keywords": BACKUP_KEYWORDS
    },
    "posts": backup_posts,
    "comments": backup_comments
}

backup_file = os.path.join(OUTPUT_DIR, "backup_data.json")
with open(backup_file, "w", encoding="utf-8") as f:
    json.dump(backup_data, f, indent=2, ensure_ascii=False)

# Security data
security_data = {
    "metadata": {
        "category": "security",
        "sorted_at": data["metadata"]["extracted_at"],
        "total_posts": len(security_posts),
        "total_comments": len(security_comments),
        "keywords": SECURITY_KEYWORDS
    },
    "posts": security_posts,
    "comments": security_comments
}

security_file = os.path.join(OUTPUT_DIR, "security_data.json")
with open(security_file, "w", encoding="utf-8") as f:
    json.dump(security_data, f, indent=2, ensure_ascii=False)

# Both data (items with equal mentions)
both_data = {
    "metadata": {
        "category": "both",
        "note": "Items with equal backup and security keyword counts",
        "sorted_at": data["metadata"]["extracted_at"],
        "total_posts": len(both_posts),
        "total_comments": len(both_comments)
    },
    "posts": both_posts,
    "comments": both_comments
}

both_file = os.path.join(OUTPUT_DIR, "both_data.json")
with open(both_file, "w", encoding="utf-8") as f:
    json.dump(both_data, f, indent=2, ensure_ascii=False)

# ----------------------------
# PRINT SUMMARY
# ----------------------------

print("\n" + "=" * 70)
print("===== SORTING COMPLETE =====")
print("=" * 70)

print(f"\nBACKUP:")
print(f"  Posts: {len(backup_posts)}")
print(f"  Comments: {len(backup_comments)}")
print(f"  File: {backup_file}")

print(f"\nSECURITY:")
print(f"  Posts: {len(security_posts)}")
print(f"  Comments: {len(security_comments)}")
print(f"  File: {security_file}")

print(f"\nBOTH (equal mentions):")
print(f"  Posts: {len(both_posts)}")
print(f"  Comments: {len(both_comments)}")
print(f"  File: {both_file}")