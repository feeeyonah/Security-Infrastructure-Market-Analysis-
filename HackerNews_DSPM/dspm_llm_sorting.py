
from notopenai import NotOpenAI
import glob
import json
import time

# Load the JSON files
json_files = glob.glob('hn_dspm_outputs/hn_dspm_texts_Q*.json')

# Initialize an empty dictionary to store the loaded texts
quarterly_texts = {}

print(f"Found {len(json_files)} JSON files.")

# Loop through each file and load its content
for file_path in json_files:
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            quarterly_texts[file_path] = data
        print(f"Loaded {len(data)} texts from {file_path}")
    except Exception as e:
        print(f"Error loading {file_path}: {e}")

print("All quarterly JSON files processed and loaded into 'quarterly_texts'.")

# Instantiate the OpenAI client
client = NotOpenAI(api_key="664161c3-c443-453f-b1d5-cdb0aee1175f")

# Compressed classification rules (~50 tokens vs ~300 tokens)
CLASSIFICATION_RULES = """Classify as:
- vendor_noise: Company/vendor content promoting products, hiring, funding, or marketing
- practitioner_signal: Engineers discussing real operational problems, tradeoffs, or experiences
- ambiguous: Insufficient evidence

Return only: 'vendor_noise', 'practitioner_signal', or 'ambiguous'"""

def classify_text_with_chatgpt(text_content, max_chars=800):
    """
    Classifies a given text using the ChatGPT API based on predefined rules.

    Args:
        text_content (str): The text to be classified.
        max_chars (int): Maximum characters to send to API (truncates if longer)

    Returns:
        str: The classification label ('vendor_noise', 'practitioner_signal', 'ambiguous'),
             or 'error' if an API call fails or response is malformed.
    """
    if not text_content or not isinstance(text_content, str):
        return 'ambiguous'  # Cannot classify empty or non-string content

    # Truncate long texts to save tokens
    text_to_classify = text_content[:max_chars] if len(text_content) > max_chars else text_content

    try:
        prompt = f"{CLASSIFICATION_RULES}\n\nText: {text_to_classify}\n\nClassification:"

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        classification = response.choices[0].message.content.strip().lower()

        if classification in ['vendor_noise', 'practitioner_signal', 'ambiguous']:
            return classification
        else:
            print(f"Warning: Unexpected classification format: {classification}. Returning 'ambiguous'.")
            return 'ambiguous'

    except Exception as e:
        print(f"Error during API call for text classification: {e}")
        return 'error'

print("OpenAI client initialized and classify_text_with_chatgpt function defined.")


filtered_texts_by_quarter = {}
deleted_counts_by_quarter = {}

for file_path, texts in quarterly_texts.items():
    quarter_name = file_path.replace('hn_dspm_texts_', '').replace('.json', '')
    practitioner_signal_and_ambiguous_texts = []
    vendor_noise_count = 0

    print(f"\nProcessing {quarter_name}: {len(texts)} texts")

    for i, text in enumerate(texts):
        # Progress update every 50 items
        if i % 50 == 0 and i > 0:
            print(f"  {i}/{len(texts)} processed, {vendor_noise_count} vendor_noise found")

        # Classify (truncation happens inside the function)
        classification = classify_text_with_chatgpt(text)
        time.sleep(2.0)  # Minimal rate limiting (reduced from 2.0s)

        if classification in ['practitioner_signal', 'ambiguous']:
            practitioner_signal_and_ambiguous_texts.append(text)  # Keep original full text
        elif classification == 'vendor_noise':
            vendor_noise_count += 1
        else:
            # Keep unclassified texts (shouldn't happen with retry logic)
            practitioner_signal_and_ambiguous_texts.append(text)

    filtered_texts_by_quarter[quarter_name] = practitioner_signal_and_ambiguous_texts
    deleted_counts_by_quarter[quarter_name] = vendor_noise_count

    # Save filtered results back to the original JSON file
    try:
        with open(file_path, 'w') as f:
            json.dump(practitioner_signal_and_ambiguous_texts, f, indent=2)
        print(
            f"  ✓ Saved {len(practitioner_signal_and_ambiguous_texts)} texts to {file_path} (removed {vendor_noise_count})")
    except Exception as e:
        print(f"  ✗ Error saving {file_path}: {e}")

print(f"Total vendor_noise removed: {sum(deleted_counts_by_quarter.values())}")

# VENDOR_NOISE IGNORED: 9