import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))

import os
import faiss
import pickle
from logger import logger
from configuration_app.create_index import DEFAULT_EMBEDDING_MODEL, Document, embed_texts

# Set by initialize_chat when the server runs with --mock
MOCK = False

class DocumentRetrieverFAISS:
    def __init__(self, index_path, embedding_model=DEFAULT_EMBEDDING_MODEL):
        self.embedding_model = embedding_model
        self.index_path = str(index_path.absolute()) + ".faiss"
        self.metadata_path = str(index_path.absolute()) + ".pkl"
        self.index = self._load_faiss_index()
        self.metadata = self._load_metadata()

    def _load_faiss_index(self):
        logger.info(f'Loading {self.index_path}')
        if not os.path.exists(self.index_path):
            raise FileNotFoundError(f"FAISS index file not found at {self.index_path}")
        return faiss.read_index(self.index_path)

    def _load_metadata(self):
        logger.info(f'Loading {self.metadata_path}')
        with open(self.metadata_path, "rb") as f:
            return pickle.load(f)
        
    def get_embedding(self, text):
        text = text.replace("\n", " ")
        vector = embed_texts([text], model=self.embedding_model, mock=MOCK, mock_dimensions=self.index.d)
        if vector.shape[1] != self.index.d:
            raise ValueError(f'{self.index_path} has {self.index.d} dimensions, but {self.embedding_model} gives '
                             f'{vector.shape[1]}. Build the index again or set embedding_model in properties.json.')
        return vector

    def similarity_search(self, query, k=4):
        logger.debug(f'SEARCH on {self.index_path}')
        # Generate a query vector using the class instance
        query_vector = self.get_embedding(query)

        distances, docids = self.index.search(query_vector, k)
        logger.debug(f'----- Found {len(docids[0])} documents')

        similar_documents = []
        content_hashes = set()

        metadata_length = len(self.metadata)

        for idx, distance in zip(docids[0], distances[0]):
            # FAISS returns -1 when the index has fewer than k entries
            if idx < 0 or idx >= metadata_length:
                continue

            doc_metadata = self.metadata[idx]
            content = doc_metadata.get('content', '')

            # Calculate content hash 
            chash = hash(content)
            # Check uniqueness by content hash
            if chash not in content_hashes:
                content_hashes.add(chash) 
                doc = Document(**doc_metadata)
                
                doc_dict = {key: value for key, value in doc.__dict__.items()}
                doc_dict['score'] = round(1 / (1 + distance), 4)
                
                similar_documents.append(doc_dict)

        return similar_documents
