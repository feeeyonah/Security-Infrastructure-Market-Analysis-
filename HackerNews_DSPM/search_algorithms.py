import requests
import time
from datetime import datetime, timedelta

# Hacker News API base URL
HN_API_BASE = "https://hacker-news.firebaseio.com/v0"
ALGOLIA_API_BASE = "http://hn.algolia.com/api/v1"

def is_relevant(input_text, required_terms):
    """
    Takes in an input text and a list of required terms to determine whether the input_text is relevant
    """
    if not input_text:
        return False

    text_lower = input_text.lower()

    # At least one term must appear in the comment text
    has_required = any(term.lower() in text_lower for term in required_terms)

    # Filter out noise
    if not has_required:
        return False
    if len(input_text) < 5:  # Too short to be substantive
        return False

    return True

def search_hn_algolia(query, required_terms, after_date=None, before_date=None, item_type='comment'):
    """
    Search Hacker News using Algolia API (better for search functionality).

    Args:
        query: Search term
        after_date: datetime object representing the start of the search window (inclusive).
        before_date: datetime object representing the end of the search window (exclusive).
        item_type: Type of item to search ('comment', 'story', or 'all')
    """

    numeric_filters = []

    if after_date:
        after_timestamp = int(after_date.timestamp())
        numeric_filters.append(f'created_at_i>{after_timestamp}')

    if before_date:
        before_timestamp = int(before_date.timestamp())
        numeric_filters.append(f'created_at_i<{before_timestamp}')

    # Default to last 2 years if no specific dates are provided
    if not after_date and not before_date:
        cutoff_timestamp = int((datetime.now() - timedelta(days=730)).timestamp())
        numeric_filters.append(f'created_at_i>{cutoff_timestamp}')

    numeric_filters_str = ','.join(numeric_filters)

    all_results = []
    page = 0

    print(f"Searching for '{query}' (item_type: {item_type})...")

    # Determine tags based on item_type
    tags_param = 'comment'
    if item_type == 'story':
        tags_param = 'story'
    elif item_type == 'all':
        tags_param = '(story,comment)' # Search for both stories and comments

    while True:
        try:
            url = f"{ALGOLIA_API_BASE}/search_by_date"
            params = {
                'query': query,
                'tags': tags_param,  # Use the determined tags_param
                'numericFilters': numeric_filters_str,
                'page': page,
                'hitsPerPage': 100
            }

            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            hits = data.get('hits', [])
            if not hits:
                break

            for hit in hits:
                current_item_type = hit.get('type')
                story_text = hit.get('story_text')
                comment_text = hit.get('comment_text')

                # Infer item_type if not explicitly provided by Algolia API
                if current_item_type is None:
                    if story_text:
                        current_item_type = 'story'
                    elif comment_text:
                        current_item_type = 'comment'
                    else:
                        current_item_type = 'unknown' # Fallback

                item_dict = {
                    'hn_url': f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                    'created_at': datetime.fromtimestamp(hit.get('created_at_i')),
                    'text': None,
                }

                if current_item_type == 'story':
                    item_dict['text'] = story_text
                elif current_item_type == 'comment':
                    item_dict['text'] = comment_text

                all_results.append(item_dict)

            # Check if there are more pages
            if page >= data.get('nbPages', 0) - 1:
                break

            page += 1
            time.sleep(0.5)  # Be respectful to the API

        # If anything in the 'try' block goes wrong, then raise exception
        except Exception as e:
            print(f"Error on page {page}: {e}")
            break

    # Filter results for DSPM relevance before returning (using list comprehension)
    filtered_results = [r for r in all_results if is_relevant(r.get('text', ''), required_terms)]

    print(f"Total results before filtering: {len(all_results)}")
    print(f"Results after DSPM filtering: {len(filtered_results)}\n")

    return filtered_results