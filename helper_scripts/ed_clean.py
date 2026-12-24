import argparse
import json
import re
from pathlib import Path

# Fields to be removed from each JSON object
fields_to_remove = [
    "url", "type", "number", "votes", "views", "unique_views", 
    "private", "anonymous", "endorsed", "created_at", "user", "document", "subsubcategory"
]

def process_comments(
    comments: list[dict]
):
    # full type: list[dict[str: str | int | dict | list[dict[...]]]]
    for comment in comments:
        # Remove specified fields from the comment
        for field in fields_to_remove:
            if field in comment:
                del comment[field]
                # print(f"extra field is found in comment: {field}")
        
        # Recursively process nested comments if they exist
        if "comments" in comment:
            process_comments(comment["comments"])
            if len(comment["comments"]) == 0:
                del comment["comments"]
        
        if "answers" in comment:
            process_comments(comment["answers"])
            if len(comment["answers"]) == 0:
                del comment["answers"]
    
    return

def remove_fields_from_json(
    input_file:  str,
    output_file: str=None
):
    try:
        # Load JSON data from the file
        with open(input_file, 'r', encoding="utf-8") as file:
            data = json.load(file)

        # NOTE: data: list[dict[str: str | int | dict | list[dict[...]]]]]

        # Process each JSON object in the list
        for item in data:
            # removes fields in fields_to_remove
            for field in fields_to_remove:
                if field in item:
                    del item[field]
            
            # Process comments recursively
            if "comments" in item:
                process_comments(item["comments"])
                if len(item["comments"]) == 0:
                    del item["comments"]

            if "answers" in item:
                process_comments(item["answers"])
                if len(item["answers"]) == 0:
                    del item["answers"]
                 

        # Define the output file
        if output_file is None:
            output_file = input_file
        
        # Save the modified data to the output file
        with open(output_file, 'w') as file:
            json.dump(data, file, indent=4)
        
        print("JSON data has been processed and saved successfully.")

    except Exception as e:
        print(f"An error occurred: {e}")
        raise
    
    return

def filter_json_by_category(
    input_file_path:    str,
    output_file_path:   str,
    category_filter:    str,
    subcategory_filter: str
):
    # Read the JSON file
    with open(input_file_path, 'r', encoding="utf-8") as file:
        data = json.load(file)
    
    # NOTE: data: list[dict[str: str | int | dict | list[dict[...]]]]]

    # Filter the data based on category and subcategory
    filtered_data = []

    if subcategory_filter:
        filtered_data = [item for item in data if item.get('category') == category_filter and item.get('subcategory') == subcategory_filter]
    else:
        filtered_data = [item for item in data if item.get('category') == category_filter]
    
    # Save the filtered data to a new JSON file
    with open(output_file_path, 'w') as file:
        json.dump(filtered_data, file, indent=4)
    
    return

def make_filtered_json_files(cleaned_input_path: str) -> None:
    # Writes one file per category, next to the input file. Subcategories are not handled.
    input_path = Path(cleaned_input_path)
    with open(input_path, 'r', encoding="utf-8") as file:
        categories = {item.get('category') for item in json.load(file)} - {None}

    for category in sorted(categories):
        suffix = re.sub(r'\W+', '-', category).strip('-').lower()
        output_path = input_path.with_name(f'{input_path.stem}-{suffix}.json')
        filter_json_by_category(input_path, output_path, category, None)


def main():
    parser = argparse.ArgumentParser(
        description='Remove user fields from an Ed Discussion export, then split it by category.')
    parser.add_argument('input', help='JSON file exported from Ed Discussion')
    parser.add_argument('output', help='where to write the cleaned JSON file')
    args = parser.parse_args()

    remove_fields_from_json(args.input, args.output)
    make_filtered_json_files(args.output)


if __name__ == '__main__':
    main()
