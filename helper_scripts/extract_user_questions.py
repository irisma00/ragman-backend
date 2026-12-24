import ast
import os
import csv

def load_duplicate_files(file_path):
    # Initialize an empty list to hold the file names
    file_names = []

    # Open the file and read each line
    with open(file_path, 'r') as file:
        for line in file:
            # Strip newline characters and any trailing whitespace
            filename = line.strip() 
            # Append the filename to the list
            file_names.append(filename)

    return file_names

def extract_user_content(data):
    # Initialize an empty list to store extracted content
    user_content = []

    # Iterate over each dictionary in the JSON data
    for item in data:
        # Check if the dictionary has 'role' as 'user' and 'content' key
        if 'role' in item and item['role'] == 'user' and 'content' in item:
            # Append the content to the user_content list
            user_content.append(item['content'])

    return user_content

def process_file(file_path, output_csv_path, filename):
    # Check if it's a text file
    if file_path.endswith(".txt") and filename not in duplicates:
        with open(file_path, 'r') as file:
            # Extract filename without extension
            filename = os.path.splitext(os.path.basename(file_path))[0]
            # Assuming the file contains JSON data, use literal_eval to convert it to a Python object
            file_data = ast.literal_eval(file.read())

            # Extract user content and append to the CSV file
            user_contents = extract_user_content(file_data)
            with open(output_csv_path, 'a', newline='', encoding='utf-8') as csvfile:
                csv_writer = csv.writer(csvfile)
                for content in user_contents:
                    csv_writer.writerow([filename, content])

def process_folder(folder_path, output_csv_path):
    # Iterate through all files in the directory
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        process_file(file_path, output_csv_path, filename)

duplicates = load_duplicate_files('duplicated_list.txt')

if __name__ == "__main__":
    # Get folder path from user input
    folder_path = input("Enter the folder path: ")

    # Get output CSV file path from user input
    output_csv_path = input("Enter the output CSV file path: ")

    # Process the folder and append user contents to the CSV file
    process_folder(folder_path, output_csv_path)

    print(f"User contents have been appended to {output_csv_path}.")
