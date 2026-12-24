# Keep only the objects of a JSON file that contain at least one keyword.
# The search ignores case and looks at the fields "title", "category", "text" and "answers".

import argparse
import json


def filter_json(input_file, output_file, keywords):
    with open(input_file, 'r', encoding='utf-8') as infile:
        data = json.load(infile)

    keywords = [keyword.lower() for keyword in keywords]
    filtered_data = []
    for obj in data:
        fields = [obj['title'], obj['category'], obj['text']] + obj.get('answers', [])
        if any(keyword in field.lower() for keyword in keywords for field in fields):
            filtered_data.append(obj)

    with open(output_file, 'w', encoding='utf-8') as outfile:
        json.dump(filtered_data, outfile, indent=2)

    return filtered_data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Keep the JSON objects that contain a keyword.')
    parser.add_argument('input', help='input JSON file')
    parser.add_argument('output', help='output JSON file')
    parser.add_argument('keywords', nargs='+', help='for example: "project 1" p1')
    args = parser.parse_args()

    kept = filter_json(args.input, args.output, args.keywords)
    print(f"{len(kept)} objects saved to {args.output}.")
