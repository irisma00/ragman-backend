# convert json fike to txt file
import json
import os

# Prompt the user for the file path
input_file_path = input("Enter the path to the input JSON file: ")
# Extract the file name from the input_file_path without the extension
input_file_name, file_extension = os.path.splitext(os.path.basename(input_file_path))
out_file = f'{input_file_name}.txt'

# Load data from the JSON file
with open(input_file_path, 'r') as json_file:
    data = json.load(json_file)

# Create or open a text file to store the extracted data
with open(out_file, 'w') as txt_file:
    # Iterate through the list of items in the JSON data
    for item in data:
        title = item['title']
        # category = item['category']
        text = item['text'].replace("\n", " ")  # Replace newline with space
        answers = item['answers']
        
        # Write the extracted data to the text file
        txt_file.write(f"Title: {title}\n")
        # txt_file.write(f"Category: {category}\n")
        txt_file.write(f"Text: {text}\n")
        if answers:
            txt_file.write("Answers:\n")
            for answer in answers:
                answer = answer.replace("\n", " ")
                txt_file.write(f"- {answer}\n")
        txt_file.write("\n")

print(f"Data extracted and stored in {out_file}")
