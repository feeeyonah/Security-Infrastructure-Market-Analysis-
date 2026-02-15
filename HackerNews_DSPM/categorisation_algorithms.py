
import search_algorithms
import json
from datetime import datetime, timedelta
from pathlib import Path

TWO_YEARS = 730
THREE_MONTHS = 90

def search(searches, required_terms, category):
    """
    Takes in a list of terms to search for posts with DSPM keywords
    and writes it to a json file based on quarter.
    """

    # Define the overall time range (a quarter in the last 2 years)
    overall_end_date = datetime.now()
    overall_start_date = overall_end_date - timedelta(days=TWO_YEARS)

    current_period_start = overall_start_date
    quarter_count = 0

    while current_period_start < overall_end_date:
        quarter_count += 1
        texts_for_this_quarter = [] # List to collect texts for the current quarter

        current_period_end = current_period_start + timedelta(days=THREE_MONTHS)
        # Ensure the end date of the period does not exceed the overall_end_date
        if current_period_end > overall_end_date:
            current_period_end = overall_end_date

        print(f"Searching for period: {current_period_start.strftime('%Y-%m-%d')} to {current_period_end.strftime('%Y-%m-%d')}")

        for search_term in searches:
            results = search_algorithms.search_hn_algolia(
                search_term,
                required_terms,
                after_date=current_period_start,
                before_date=current_period_end,
                item_type='all'
            )
            if results:
                # Extract just the text from each result dictionary
                texts_from_period = [item['text'] for item in results]
                texts_for_this_quarter.extend(texts_from_period)

        # Save collected texts for the current quarter to a JSON file
        start_year = current_period_start.year
        # Calculate quarter number (1-4) based on the month
        quarter_of_year = (current_period_start.month - 1) // 3 + 1

        OUTPUT_DIR = Path(f"hn_{category}_outputs")
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        output_filename = f"hn_{category}_texts_Q{quarter_of_year}_{start_year}.json"
        output_path = OUTPUT_DIR / output_filename

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(texts_for_this_quarter, f, indent=4)

        print(f"Collected {len(texts_for_this_quarter)} texts for Q{quarter_of_year}_{start_year} saved to {output_filename}\n")

        current_period_start = current_period_end

    print(f"Successfully generated {quarter_count} quarterly JSON files.")
