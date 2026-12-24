# Indexes

Source files go in `data/expanded/<index name>`. Supported types are pdf, txt, md and json.

The script `create_index.py` splits each file into chunks, gets an embedding for each chunk and saves a FAISS index
in the folder `faiss_index`. There is one index per folder in `data/expanded`.

Run the script again after a source file changes, then restart the server.
