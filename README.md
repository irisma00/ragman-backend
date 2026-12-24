# RAGMan Backend

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Paper](https://img.shields.io/badge/paper-SIGCSE%20Virtual%202024-green.svg)](https://doi.org/10.1145/3649165.3690094)

RAGMan is an open source framework for AI tutors and assistants. They answer from your own documents.

Chat UI: [ragman-frontend](https://github.com/Mondego/ragman-frontend).

## Features

* Many assistants on one server
* Indexes PDF, text, Markdown and JSON files
* Streams replies
* Summarizes long chats
* Stores chats and feedback in SQLite
* Mock mode: try it with no API key

## Contents

[Quick start](#quick-start) ·
[Run it with OpenAI](#run-it-with-openai) ·
[Add an assistant](#add-an-assistant) ·
[Project layout](#project-layout) ·
[Contributing](#contributing) ·
[Papers](#papers) ·
[Citation](#citation)

## Quick start

### Requirements

* Python 3.12 or higher
* An OpenAI API key (not needed in mock mode)
* For PDF files only: `poppler` and `tesseract`
    ```sh
    sudo apt install poppler-utils tesseract-ocr   # Debian, Ubuntu
    brew install poppler tesseract                 # macOS
    ```

### Install

```sh
git clone https://github.com/irisma00/ragman-backend.git
cd ragman-backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Try it without a key

Mock mode never calls OpenAI. The reply is always the same.

```sh
python configuration_app/create_index.py assistants/00000000-0000-0000-0000-000000000001 --mock
python server/app.py --mock
```

In a second terminal:

```sh
curl http://127.0.0.1:5000/assistants
curl -N http://127.0.0.1:5000/chat -H 'Content-Type: application/json' -d '{
  "aid": "00000000-0000-0000-0000-000000000001",
  "cid": "test-1",
  "position": 0,
  "message": {"role": "user", "content": "How do I create an index?"}
}'
```

## Run it with OpenAI

OpenAI charges for these calls.

1. Copy `.env.example` to `.env`. Add your key.
2. Rebuild the index. Mock indexes do not work here.
    ```sh
    python configuration_app/create_index.py assistants/00000000-0000-0000-0000-000000000001
    ```
3. Start the server.
    ```sh
    python server/app.py
    ```

The server has no login. Do not expose it to the internet.

Server options:

* `--port`: default 5000
* `--mock`: no OpenAI calls
* `--sthreads`: number of summary threads
* `--debug`: Flask debug mode

Optional settings in `.env`:

* `OPENAI_MODEL`: default `gpt-6-luna`
* `OPENAI_EMBEDDING_MODEL`: default `text-embedding-3-large`. Rebuild your indexes after a change.

## Configuration app

Start the server first. Then run:

```sh
streamlit run configuration_app/ragman_ui.py
```

The form sends a ZIP file to the server. The server does not save it yet. For another server address, set
`RAGMAN_API_URL`.

## Add an assistant

1. Copy the folder `assistants/00000000-0000-0000-0000-000000000001`.
2. Name it with a new id.
3. Edit `properties.json` and `prompts.json`. Set `aid` to the new id.
4. Put your files in `data/expanded/<index name>/`.
5. Run `create_index.py` on the folder.
6. Restart the server.

More details: `assistants/README.md`.

Only use `.pkl` index files you trust. They can run code.

## Data

* Chats: `storage/ragman.db`
* Logs, with chat text: `logs/`

Git ignores both.

## Project layout

| Folder | Content |
|---|---|
| `server/` | Flask server |
| `configuration_app/` | Index script and web form |
| `assistants/` | One folder per assistant |
| `model_providers/` | OpenAI client |
| `storage/` | SQLite storage |
| `helper_scripts/` | Scripts to clean chat and forum data |
| `tests/` | Tests |

## Contributing

Issues and pull requests are welcome.

1. Fork the repo.
2. Create a branch.
3. Add a test for your change.
4. Run the tests. They need no key.
    ```sh
    python -m pytest
    ```
5. Open a pull request.

Never commit API keys or student data.

## Papers

* [Integrating AI Tutors in a Programming Course](https://doi.org/10.1145/3649165.3690094), SIGCSE Virtual 2024
* [Development of a CDH-Specific Conversational Assistant Using RAG](https://doi.org/10.1007/978-3-031-88346-0_3),
  IPLDSC 2025

## Citation

Please cite the first paper for RAGMan. Cite the second for the CDH assistant.

```bibtex
@inproceedings{ma2024ragman,
  author    = {Ma, Iris and Krone Martins, Alberto and Lopes, Cristina Videira},
  title     = {Integrating AI Tutors in a Programming Course},
  booktitle = {Proceedings of the 2024 ACM Virtual Global Computing Education Conference V. 1 (SIGCSE Virtual 2024)},
  year      = {2024},
  publisher = {ACM},
  address   = {New York, NY, USA},
  doi       = {10.1145/3649165.3690094}
}

@inproceedings{klotzman2025cdh,
  author    = {Klotzman, Vanessa and Lopes, Cristina V. and Schomberg, John and Armanyous, Yostina S. and
               Linden, Danielle and Ma, Iris and Giron, Andreina and Yu, Peter and Ahmad, Hira and
               Goodman, Laura F. and Kabeer, Mustafa and Guner, Yigit},
  title     = {Development of a {CDH}-Specific Conversational Assistant Using {RAG}},
  booktitle = {Pediatric and Lifespan Data Science},
  series    = {Communications in Computer and Information Science},
  pages     = {31--46},
  year      = {2025},
  publisher = {Springer Nature Switzerland},
  doi       = {10.1007/978-3-031-88346-0_3}
}
```

## Authors

Iris Ma, [Vanessa Ilana Klotzman](https://github.com/vanessailana), Alberto Krone Martins and Cristina Videira
Lopes.

Contributors: [Hank Chang](https://github.com/hack4chang), [Derek Xu](https://github.com/hctsmsl2018) and
[Custo Yang](https://github.com/custoyang).

## License

[GPL-3.0](LICENSE)
