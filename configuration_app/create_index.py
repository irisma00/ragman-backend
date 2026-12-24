import logging
import os
import sys
import pickle
import numpy as np
import faiss
from openai import OpenAI
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from logger import logger
from dotenv import load_dotenv
import csv
import re 
import argparse
import json
import zlib
from typing import List


load_dotenv()
EMBEDDING_ADA = "text-embedding-ada-002"
EMBEDDING3_LARGE = "text-embedding-3-large"
DEFAULT_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL") or EMBEDDING3_LARGE
MOCK_DIMENSIONS = 3072  # same size as text-embedding-3-large


def embed_texts(texts, model=DEFAULT_EMBEDDING_MODEL, mock=False, mock_dimensions=MOCK_DIMENSIONS):
    """
    Return one embedding per text, as a float32 array with one row per text.
    With mock=True, hash the words instead of calling OpenAI. This is free and
    needs no key, but it only matches texts that share words.
    """
    if mock:
        vectors = np.zeros((len(texts), mock_dimensions), dtype="float32")
        for row, text in zip(vectors, texts):
            for word in re.findall(r"\w+", text.lower()):
                row[zlib.crc32(word.encode("utf-8")) % mock_dimensions] += 1
            row /= np.linalg.norm(row) or 1
        return vectors

    response = OpenAI().embeddings.create(input=texts, model=model)
    return np.array([item.embedding for item in response.data], dtype="float32")


class Document:
    def __init__(self, content, filename, page, **kwargs):
        self.filename = filename
        self.page = page
        self.content = content

        # Remove keys that should not be updated from kwargs
        for key in ['filename', 'page', 'content']:
            kwargs.pop(key, None)

        # Update attributes from kwargs
        self.__dict__.update({k: v for k, v in kwargs.items() if v is not None and v != ''})
                 

    def __str__(self):
        result = f"Document(filename={self.filename}, page={self.page}, "

        attributes = vars(self)
        for key, value in attributes.items():
            if key not in ['filename', 'page', 'content']:
                result += f"{key}={value}, "
        
        result += f"content={self.content})"
        return result


def trim_references_section(text):
    """
    Trim content after a 'References' section in the given text.
    The function is designed to be flexible with the section heading.
    """
    # Match any line that contains the word 'references' regardless of case and formatting
    references_pattern = re.compile(r'^.*\breferences\b.*$', re.IGNORECASE | re.MULTILINE)
    match = references_pattern.search(text)
    if match:
        return text[:match.start()]  # Return text up to 'References' section
    return text


def split(raw_text, filename, page, additional_attrs={}, chunk_size=1000, chunk_overlap=200) -> List[Document]:
    """
    Modified split function to account for page numbers in document chunking.
    """
    logging.info(f'Starting to split document: {filename}')

    documents: List[Document] = []
    start = 0
    chunk_count = 0  # Initialize a counter for chunks

    raw_text = trim_references_section(raw_text)
    
    while start < len(raw_text):
        end = min(start + chunk_size, len(raw_text))
        chunk = raw_text[start:end].strip()
        if chunk:
            documents.append(Document(chunk, filename, page, **additional_attrs))
            chunk_count += 1
            logging.debug(f'Created chunk {chunk_count} for document: {filename}, Page: {page}')
        start += chunk_size - chunk_overlap
    
    logging.info(f'Finished splitting document: {filename}. Total chunks created: {chunk_count}')
    return documents


def split_json(data_array, chunk_size=2000, chunk_overlap=200):
    documents = []

    if data_array:
        # data_array = json_data.get("data")
        if data_array:
            for index, item in enumerate(data_array):

                raw_text = json.dumps(item)
                filename = item['title']
                page = index

                logging.info(f'Starting to split document: {filename}, Page: {page}')

                start = 0
                chunk_count = 0  # Initialize a counter for chunks

                while start < len(raw_text):
                    end = min(start + chunk_size, len(raw_text))
                    chunk = raw_text[start:end].strip()
                    if chunk:
                        doc = Document(chunk, filename, page)
                        documents.append(doc)
                        chunk_count += 1
                        logging.debug(f'Created chunk {chunk_count} for document: {filename}, Page: {page}')
                    start += chunk_size - chunk_overlap

        logging.info(f'Finished splitting document: {filename}, Page: {page}. Total chunks created: {chunk_count}')

    return documents

# 'utf-8'
# latin 'ISO-8859-1'

def load_data_from_json(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)
        return data


def load_data_from_txt(file_path):
    txt = file_path.read_text(encoding='utf-8')
    return txt


def get_text_from_pdf_with_ocr(pdf_path):
    # Imported here because only PDF files need these, and the poppler and tesseract programs
    from pdf2image import convert_from_path
    import pytesseract

    images = convert_from_path(pdf_path, 500)
    for page_num, image in enumerate(images, start=1):
        page_text = pytesseract.image_to_string(image, lang='eng')
        yield page_num, page_text


def generate_embeddings(documents, model=DEFAULT_EMBEDDING_MODEL, mock=False):
    embeddings_list = []
    batch_size = 16
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = []
        for i in range(0, len(documents), batch_size):
            document_batch = documents[i:i+batch_size]
            futures.append(executor.submit(get_embeddings_batch, document_batch, model=model, mock=mock))
        for future in tqdm(futures, desc="Generating embeddings"):
            embeddings_list.append(future.result())
    return np.vstack(embeddings_list)


def get_embeddings_batch(document_batch, model=DEFAULT_EMBEDDING_MODEL, mock=False):
    texts = [doc.content.replace("\n", " ") for doc in document_batch]
    return embed_texts(texts, model=model, mock=mock)


def load_csv_mapping(csv_path):
    csv_mapping = {}
    headers = []
    
    if csv_path and csv_path is not None:
        with open(csv_path, 'r', encoding='utf-8') as csv_file:
            csv_reader = csv.reader(csv_file)
            try:
                headers = next(csv_reader)  # Attempt to read the header row
            except StopIteration:
                print("Error: CSV file is empty or does not contain a header row.")
                return headers, csv_mapping
            
            if not headers:
                print("Error: CSV file does not contain a header row.")
                return headers, csv_mapping
            
            for row in csv_reader:
                key = row[0].strip()
                values = {headers[i].strip(): row[i].strip() for i in range(1, len(headers))}
                csv_mapping[key] = values
                
    return headers, csv_mapping


def index_files(data_path, extensions, index_path, csv_path=None, model=DEFAULT_EMBEDDING_MODEL, mock=False):
    logger.info(f'Creating index for {data_path}')
    all_documents: List[Document] = []
    csv_mapping = None
    headers = None

    # Load DOI and Title mapping from the CSV file
    if csv_path is not None:
        headers, csv_mapping = load_csv_mapping(csv_path)

    # Processing files to extract text and generate document chunks
    files = [Path(f) for f in data_path.iterdir() if f.suffix.lower() in extensions]
    for file_path in tqdm(files, desc="Processing files"):
        logger.debug(f"Processing file: {file_path}")
        
        # Use the full filename including extension for lookup, for exact match
        filename_with_extension = file_path.name
        variables = {}

        if headers is not None and csv_mapping is not None and filename_with_extension in csv_mapping:   
            values = csv_mapping[filename_with_extension]      
            for header in headers:  # Skip the first header (filename) as it is used as key
                if header != '' and header!="filename" and header in values and values[header] != '':
                    variables[header] = values.get(header)

        if file_path.suffix.lower() == ".pdf":
            for page_number, page_text in get_text_from_pdf_with_ocr(file_path):
                documents = split(page_text, filename_with_extension, page_number, additional_attrs=variables)
                all_documents.extend(documents)

        elif file_path.suffix.lower() == ".json":
            text = load_data_from_json(file_path)
            documents = split_json(text)
            all_documents.extend(documents)   
            
        elif file_path.suffix.lower() in extensions and file_path.suffix.lower() != ".pdf" and file_path.suffix.lower() != ".json": #any kind of files besides pdf
            text = load_data_from_txt(file_path)
            documents = split(text, filename_with_extension, 1, additional_attrs=variables)  # Adjusted to use full filename
            all_documents.extend(documents)

        else:
            logger.warning(f'Unrecognized extension {file_path.suffix}')

    # Continue with document processing, embedding generation, and FAISS indexing as before
    if not all_documents:
        logger.warning(f'No text found in {data_path}. No index was created.')
        return

    embeddings = generate_embeddings(all_documents, model=model, mock=mock)
    dimensionality = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimensionality)
    index.add(embeddings)

    # Serialize the FAISS index and metadata for persistence
    faiss.write_index(index, f"{index_path}.faiss")

    metadata = []
    metadata = [{key: value for key, value in vars(doc).items()} for doc in all_documents]

    with open(f"{index_path}.pkl", "wb") as f:
        pickle.dump(metadata, f)
    
    logger.info(f'Index and metadata saved. FAISS index: {index_path}.faiss, Metadata: {index_path}.pkl')


def create_indices(assistant_directory, csv_path=None, mock=False):
    logger.info(f'Creating indices for {assistant_directory}')
    root_path = Path(assistant_directory)
    model = DEFAULT_EMBEDDING_MODEL
    if (root_path / "properties.json").is_file():
        model = load_data_from_json(root_path / "properties.json").get("embedding_model", model)
    expanded_data_path = root_path / "data" / "expanded"
    index_root_path = root_path / "faiss_index"
    index_root_path.mkdir(exist_ok=True)

    folders = [f for f in expanded_data_path.iterdir() if f.is_dir()]
    for f in folders:
        name = Path(f).name
        index_files(f, ['.pdf', '.txt', '.json', '.md'], str(index_root_path / name), csv_path, model=model, mock=mock)


def main():
    parser = argparse.ArgumentParser(description='Process some paths.')
    parser.add_argument('path', type=str, help='The assistant root path')
    parser.add_argument('-csv', '--csv_path', type=str, help='CSV file with extra fields per file (first column: filename)', default=None)
    parser.add_argument('-m', '--mock', action='store_true', help='Create a test index without calling OpenAI')

    args = parser.parse_args()

    path = Path(args.path)
    csv_path = args.csv_path

    create_indices(path, csv_path, mock=args.mock)


if __name__ == "__main__":
    main()
