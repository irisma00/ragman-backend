import json
from collections import defaultdict

# Prompt the user for the file path
input_file_path = input("Enter the path to the input JSON file: ")

# Read the input JSON file
try:
    with open(input_file_path, 'r') as f:
        data = json.load(f)
except FileNotFoundError:
    print(f"File not found: {input_file_path}")
    exit(1)

# Create a defaultdict to store items by category
category_items = defaultdict(list)

# Count the number of items in each category
category_counts = defaultdict(int)

# Categorize the items and count them
for item in data:
    category = item['category']
    category_items[category].append(item)
    category_counts[category] += 1

# Write separate JSON files for each category
for category, items in category_items.items():
    output_file = f'{category}.json'
    with open(output_file, 'w') as f:
        json.dump(items, f, indent=4)
    print(f'Saved {category} category to {output_file}')

# Print the count of items in each category
for category, count in category_counts.items():
    print(f'{category}: {count} items')
