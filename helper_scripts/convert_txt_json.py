import os
import json

def convert_txt_to_json(folder_path, output_folder):
    # Check if the provided path is a directory
    if not os.path.isdir(folder_path):
        print(f"The provided path '{folder_path}' is not a directory.")
        return
    os.makedirs(output_folder, exist_ok=True)
    # Iterate through each file in the directory
    for filename in os.listdir(folder_path):
        # Construct the full path of the file
        file_path = os.path.join(folder_path, filename)

        # Check if the file is a text file
        if filename.endswith(".txt"):
            # Read the JSON data from the text file
            with open(file_path, 'r') as txt_file:
                json_data = json.load(txt_file)

            # Construct the output JSON file path
            output_file_path = os.path.join(output_folder, os.path.splitext(filename)[0] + ".json")

            # Write the JSON data to the new JSON file
            with open(output_file_path, 'w') as json_file:
                json.dump(json_data, json_file, indent=2)

            # print(f"Converted '{filename}' to '{output_file_path}'")

if __name__ == "__main__":
    # Get the folder path from the user
    folder_path = input("Enter the folder path containing text files: ")

    output_folder = input("Enter the output folder path: ")

    # Convert text files to JSON files
    convert_txt_to_json(folder_path, output_folder)
