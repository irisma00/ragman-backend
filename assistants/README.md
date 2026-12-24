# Assistants

One folder per assistant. The server loads them at start.

* `properties.json`: id, name, role, status, temperature. Optional: `embedding_model`.
* `prompts.json`: messages sent before and after the chat
* `data/expanded/<index name>/`: source files (`.pdf`, `.txt`, `.md`, `.json`)
* `faiss_index/`: indexes from `create_index.py`

In `prompts.json`, `{<index name>_ctx}` becomes the text found in that index.
A `.json` source file is a list of objects. Each needs a `title`.

Git ignores new folders here. This protects private data.

## Congenital Diaphragmatic Hernia (CDH) assistant

A research demo. Not medical advice. See [the paper](https://doi.org/10.1007/978-3-031-88346-0_3).
This repo indexes only three open access papers. The assistant in the paper may differ.

Papers belong to their authors and publishers.

These PDFs are unchanged. License: Creative Commons Attribution.

* `CRIEM2017-9175710.pdf`: Congenital Diaphragmatic Hernia Presenting in a 7-Day-Old Infant. https://doi.org/10.1155/2017/9175710
* `s00383-022-05303-y.pdf`: Minimal access surgery for congenital diaphragmatic hernia: surgical tricks to facilitate anchoring the patches to the ribs. https://doi.org/10.1007/s00383-022-05303-y
* `s12880-021-00548-w.pdf`: Reference range of fetal thorax using two-dimensional and three-dimensional ultrasound VOCAL technique and application in fetal thoracic malformations. https://doi.org/10.1186/s12880-021-00548-w
