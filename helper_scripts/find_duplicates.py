import ast
import csv
import json
from pathlib import Path

def extract_user_content(data):
    # Initialize an empty list to store extracted content
    entry = []
    count = 0
    # Iterate over each dictionary in the JSON data

    for item in data:
        if(count < 3):
            entry.append(item)
            count = count + 1

    return entry

def check_role_order(entry):
    if len(entry) > 0:
        pass

def remove_most_entries(duplicates, file_counts):
    # Adjust the duplicates list by removing the file with the most entries from each group
    for i, files in enumerate(duplicates):
        if files:
            file_with_most_entries = max(files, key=lambda x: file_counts[x])
            duplicates[i].remove(file_with_most_entries)
    return duplicates

def find_duplicates_and_count(folder_path):
    folder = Path(folder_path)
    if not folder.is_dir():
        raise ValueError("The provided path does not point to a directory")
    
    content_dict = {}
    file_counts = {}
    duplicates = []
    
    for file_path in folder.glob('*.txt'):
        # print(f'file path: {file_path}')
        with open(file_path, 'r') as file:
            try:
                # data = json.load(file)
                data = ast.literal_eval(file.read())
                # print(f'data is: {data}')
                content_to_check = json.dumps(data[:2], sort_keys=True)
            except (ValueError, SyntaxError):
                # If the file cannot be read, skip this file
                continue
            
            # Store the count of entries in file_counts dictionary
            file_counts[file_path.name] = len(data)
            
            content_hash = hash(content_to_check)
            
            if content_hash in content_dict:
                content_dict[content_hash].append(file_path.name)
            else:
                content_dict[content_hash] = [file_path.name]
    
    # Prepare the duplicate file list and find the file with the most entries
    for files in content_dict.values():
        if len(files) > 1:
            duplicates.append(files)
    

    return duplicates, file_counts

def combine_lists(nested_lists):
    combined_list = []
    for sublist in nested_lists:
        combined_list.extend(sublist)
    return combined_list

def write_list_to_file(combined_list, file_name):
    with open(file_name, 'w') as file:
        for item in combined_list:
            file.write(f"{item}\n")

def write_results(folder, duplicates, file_counts):
        # Write the result alongside the file with most entries to a CSV file
    with open(folder / 'duplicates.csv', 'w', newline='') as csvfile:
        fieldnames = ['Duplicate Files', 'File Counts', 'File With Most Entries']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

        writer.writeheader()
        for file_group in duplicates:
            file_counts_str = ", ".join([f"{file}:{file_counts[file]}" for file in file_group])
            # Find the file with the most entries in this group
            file_with_most_entries = max(file_group, key=lambda x: file_counts[x])
            writer.writerow({
                'Duplicate Files': ", ".join(file_group),
                'File Counts': file_counts_str,
                'File With Most Entries': file_with_most_entries
            })


# Replace 'your_folder_path_here' with your actual folder path
folder_path = input('enter the folder path you want to check duplication: ')
duplicate_files, file_entry_counts = find_duplicates_and_count(folder_path)
duplicates_without_most_entry = remove_most_entries(duplicate_files, file_entry_counts)
combined_duplicate_list = combine_lists(duplicates_without_most_entry)
write_list_to_file(combined_duplicate_list, 'duplicated_list.txt')

# print(f"Duplicate Files: {duplicate_files}")
# print(f"File Entry Counts: {file_entry_counts}")