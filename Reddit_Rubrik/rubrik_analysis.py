"""
BERT-based Sentiment Analysis for Reddit Data

This script uses a fine-tuned BERT model for sentiment analysis on posts in
the security and backup json files.

Model: cardiffnlp/twitter-roberta-base-sentiment-latest
- Trained on 124M tweets
- Better at social media/informal text
- Outputs: negative, neutral, positive with confidence scores
"""

import json
from datetime import datetime
from collections import defaultdict
from transformers import AutoModelForSequenceClassification, AutoTokenizer, AutoConfig
import torch
import numpy as np
import csv

DATA_FILES = ["security", "data"]
INPUT_FILE = f"reddit_rubrik_outputs/{DATA_FILES[0]}_data.json"  # Manually run on each file by indexing to 0 or 1
OUTPUT_DIR = "reddit_rubrik_outputs"

# Setup BERT
print("Loading BERT model (this may take a minute on first run)...")
MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"

tokenizer = AutoTokenizer.from_pretrained(MODEL)
config = AutoConfig.from_pretrained(MODEL)
model = AutoModelForSequenceClassification.from_pretrained(MODEL)

print("Model loaded successfully!\n")

def get_quarter(timestamp):
    """
    Convert Unix timestamp to quarter format: YYYY-Q#
    Example: 2024-Q1, 2024-Q2, etc.
    """
    dt = datetime.fromtimestamp(timestamp)
    quarter = (dt.month - 1) // 3 + 1
    return f"{dt.year}-Q{quarter}"

def analyze_sentiment_bert(text):
    """
    Analyze sentiment using BERT model.
    Returns scores for negative, neutral, positive and a compound score.
    """
    # Truncate text if too long (BERT has 512 token limit)
    encoded_input = tokenizer(text, return_tensors='pt', truncation=True, max_length=512)

    with torch.no_grad():
        output = model(**encoded_input)

    scores = output[0][0].detach().numpy()

    # Apply softmax to convert logits to probabilities
    exp_scores = np.exp(scores - np.max(scores))  # Subtract max for numerical stability
    scores = exp_scores / exp_scores.sum()

    # Map to labels
    ranking = scores.argsort()[::-1]

    sentiment_scores = {
        'negative': float(scores[0]),
        'neutral': float(scores[1]),
        'positive': float(scores[2])
    }

    # Calculate compound score (range -1 to 1)
    # Compound = positive - negative (normalized to -1 to 1 range)
    compound = sentiment_scores['positive'] - sentiment_scores['negative']

    # Determine category based on highest probability
    if scores[2] > scores[0] and scores[2] > scores[1]:
        category = "positive"
    elif scores[0] > scores[1] and scores[0] > scores[2]:
        category = "negative"
    else:
        category = "neutral"

    return {
        'compound': compound,
        'positive': sentiment_scores['positive'],
        'neutral': sentiment_scores['neutral'],
        'negative': sentiment_scores['negative'],
        'category': category,
        'confidence': float(max(scores))  # Confidence in the prediction
    }

# Load and analyse data

print(f"Loading data from: {INPUT_FILE}")
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

category = data["metadata"]["category"]
posts = data.get("posts", [])
comments = data.get("comments", [])

print(f"\nCategory: {category.upper()}")
print(f"Analyzing {len(posts)} posts and {len(comments)} comments...")

# Analyze posts
print("\nAnalyzing posts with BERT...")
for i, post in enumerate(posts, 1):
    text = f"{post['title']} {post['selftext']}"
    sentiment = analyze_sentiment_bert(text)

    # Add sentiment scores to post
    post['sentiment'] = sentiment
    post['quarter'] = get_quarter(post['created_utc'])

print(f"\nCompleted analyzing {len(posts)} posts")

# Analyse comments
print("\nAnalyzing comments with BERT...")
for i, comment in enumerate(comments, 1):
    sentiment = analyze_sentiment_bert(comment['text'])

    # Add sentiment scores to comment
    comment['sentiment'] = sentiment
    comment['quarter'] = get_quarter(comment['created_utc'])

    # Show preview
    preview = comment['text'][:60].replace('\n', ' ')
    print(f"  [{i}/{len(comments)}] {preview}... | Sentiment: {sentiment['category']} ({sentiment['compound']:.3f})")

print(f"\nCompleted analyzing {len(comments)} comments")

# Group by quarter

print("\nGrouping by quarter...")

quarterly_data = defaultdict(lambda: {
    'posts': [],
    'comments': [],
    'post_count': 0,
    'comment_count': 0,
    'post_sentiments': [],
    'comment_sentiments': []
})

# Group posts by quarter
for post in posts:
    quarter = post['quarter']
    quarterly_data[quarter]['posts'].append(post)
    quarterly_data[quarter]['post_count'] += 1
    quarterly_data[quarter]['post_sentiments'].append(post['sentiment']['compound'])

# Group comments by quarter
for comment in comments:
    quarter = comment['quarter']
    quarterly_data[quarter]['comments'].append(comment)
    quarterly_data[quarter]['comment_count'] += 1
    quarterly_data[quarter]['comment_sentiments'].append(comment['sentiment']['compound'])

# Calculate quarterly averages
quarterly_summary = []
for quarter in sorted(quarterly_data.keys()):
    q_data = quarterly_data[quarter]

    # Calculate averages
    avg_post_sentiment = sum(q_data['post_sentiments']) / len(q_data['post_sentiments']) if q_data['post_sentiments'] else 0
    avg_comment_sentiment = sum(q_data['comment_sentiments']) / len(q_data['comment_sentiments']) if q_data['comment_sentiments'] else 0

    # Calculate overall average (combining posts and comments)
    all_sentiments = q_data['post_sentiments'] + q_data['comment_sentiments']
    avg_overall_sentiment = sum(all_sentiments) / len(all_sentiments) if all_sentiments else 0

    quarterly_summary.append({
        'quarter': quarter,
        'post_count': q_data['post_count'],
        'comment_count': q_data['comment_count'],
        'total_count': q_data['post_count'] + q_data['comment_count'],
        'avg_post_sentiment': round(avg_post_sentiment, 3),
        'avg_comment_sentiment': round(avg_comment_sentiment, 3),
        'avg_overall_sentiment': round(avg_overall_sentiment, 3)
    })

# Save detailed data with sentiment scores as a json file
# which contains the raw sentiment scores of each text entry
output_detailed = {
    'metadata': {
        'category': category,
        'analyzed_at': datetime.now().isoformat(),
        'total_posts': len(posts),
        'total_comments': len(comments),
        'sentiment_method': 'BERT (twitter-roberta-base-sentiment)',
        'time_grouping': 'quarterly (3 months)'
    },
    'posts': posts,
    'comments': comments,
    'quarterly_summary': quarterly_summary
}

output_file_json = f"{OUTPUT_DIR}/{category}_sentiment_bert.json"
with open(output_file_json, "w", encoding="utf-8") as f:
    json.dump(output_detailed, f, indent=2, ensure_ascii=False)

# Save quarterly summary as CSV, a condensed, purely numerical representation
# of the json.
output_file_csv = f"{OUTPUT_DIR}/{category}_sentiment_bert_quarterly.csv"
with open(output_file_csv, "w", newline="", encoding="utf-8") as f:
    fieldnames = ['quarter', 'post_count', 'comment_count', 'total_count',
                  'avg_post_sentiment', 'avg_comment_sentiment', 'avg_overall_sentiment']
    writer = csv.DictWriter(f, fieldnames=fieldnames)

    writer.writeheader()
    for q in quarterly_summary:
        writer.writerow(q)

# Print summary
print("===== BERT SENTIMENT ANALYSIS COMPLETE =====")

# Average confidence
total = len(posts) + len(comments)
avg_confidence = sum([p['sentiment']['confidence'] for p in posts + comments]) / total
print(f"\nAverage model confidence: {avg_confidence:.3f}")

print(f"\nQuarterly breakdown:")
print(f"{'Quarter':<12} {'Posts':<8} {'Comments':<10} {'Avg Sentiment':<15}")
print("-" * 50)
for q in quarterly_summary:
    print(f"{q['quarter']:<12} {q['post_count']:<8} {q['comment_count']:<10} {q['avg_overall_sentiment']:<15.3f}")

print(f"\nOutput files:")
print(f"  JSON (full data): {output_file_json}")
print(f"  CSV (quarterly summary): {output_file_csv}")
print("\nNote: BERT sentiment scores range from -1 (most negative) to +1 (most positive)")
