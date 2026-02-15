import glob
import json
import matplotlib.pyplot as plt

# Load all filtered JSON files and count mentions per quarter
json_files = glob.glob('hn_dspm_outputs/hn_dspm_texts_Q*.json')

quarter_counts = {}

for file_path in json_files:
    # Extract quarter name from filename
    # e.g., 'hn_dspm_outputs/hn_dspm_texts_Q1_2024.json' -> 'Q1_2024'
    quarter_name = file_path.split('hn_dspm_texts_')[-1].replace('.json', '')

    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            quarter_counts[quarter_name] = len(data)
            print(f"{quarter_name}: {len(data)} mentions")
    except Exception as e:
        print(f"Error loading {file_path}: {e}")


# Sort quarters chronologically
def parse_quarter(quarter_str):
    """Parse quarter string like 'Q1_2024' into (year, quarter) tuple for sorting"""
    parts = quarter_str.split('_')
    if len(parts) == 2:
        quarter_num = int(parts[0].replace('Q', ''))
        year = int(parts[1])
        return (year, quarter_num)
    return (0, 0)  # fallback for unexpected format


sorted_quarters = sorted(quarter_counts.items(), key=lambda x: parse_quarter(x[0]))
quarters = [q[0] for q in sorted_quarters]
counts = [q[1] for q in sorted_quarters]

# Create the line chart
plt.figure(figsize=(12, 6))
plt.plot(quarters, counts, marker='o', linewidth=2, markersize=8, color='steelblue')
plt.xlabel('Quarter', fontsize=12)
plt.ylabel('Number of DSPM Mentions', fontsize=12)
plt.title('DSPM Mentions on HackerNews by Quarter', fontsize=14, fontweight='bold')
plt.xticks(rotation=45, ha='right')
plt.grid(True, alpha=0.3)
plt.tight_layout()

# Add count labels next to each point
for i, (quarter, count) in enumerate(zip(quarters, counts)):
    plt.text(i, count + max(counts) * 0.02, str(count),
             ha='center', va='bottom', fontsize=10, fontweight='bold')

# Save the graph
plt.savefig('hn_dspm_outputs/dspm_mentions_by_quarter.png', dpi=300, bbox_inches='tight')
print("\nGraph saved to hn_dspm_outputs/dspm_mentions_by_quarter.png")

# Show the graph
plt.show()
