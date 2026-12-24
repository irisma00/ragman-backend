"""Build an index and use the server in mock mode. No key and no OpenAI calls."""
import argparse
import importlib
import json
import shutil
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AID = "00000000-0000-0000-0000-000000000001"


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    # Work on a copy, so the tests never touch real assistants or the real database
    root = tmp_path_factory.mktemp("ragman")
    for folder in ("server", "storage", "model_providers", "configuration_app"):
        shutil.copytree(ROOT / folder, root / folder, ignore=shutil.ignore_patterns("*.db", "logs", "__pycache__"))
    shutil.copytree(ROOT / "assistants" / AID, root / "assistants" / AID,
                    ignore=shutil.ignore_patterns("faiss_index"))

    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(root)
        patch.delenv("OPENAI_API_KEY", raising=False)
        patch.syspath_prepend(str(root))
        patch.syspath_prepend(str(root / "server"))

        create_index = importlib.import_module("configuration_app.create_index")
        create_index.create_indices(root / "assistants" / AID, mock=True)

        app = importlib.import_module("app")
        args = argparse.Namespace(mock=True, sthreads=1)
        app.initialize_chat(args)
        app.initialize_feedback(args)
        yield app.app.test_client()


def ask(client, **changes):
    body = {"aid": AID, "cid": "c1", "position": 0,
            "message": {"role": "user", "content": "Which file types can I index?"}}
    body.update(changes)
    return client.post("/chat", json=body)


def wait_for(check):
    for _ in range(50):
        result = check()
        if result:
            return result
        time.sleep(0.1)
    return check()


def test_lists_assistants(client):
    data = client.get("/assistants").get_json()["data"]
    assert [assistant["aid"] for assistant in data] == [AID]


def test_lists_models(client):
    assert client.get("/models").get_json()["data"]


def test_search_finds_the_right_file_without_duplicates(client):
    retriever = sys.modules["assistants"].get_assistant(AID).retrievers["docs"]
    found = retriever.similarity_search("supported types pdf txt md json chunks", k=50)
    assert found[0]["filename"] == "indexes.md"
    assert len(found) <= len(retriever.metadata)


def test_chat_streams_and_is_stored(client):
    response = ask(client)
    assert response.status_code == 200
    events = [json.loads(line[6:]) for line in response.get_data(as_text=True).splitlines() if line]
    assert events[-1]["finish_reason"] == "stop"
    assert "AI assistant" in "".join(event["content"] for event in events)

    storage = sys.modules["chat"].Storage
    messages = wait_for(lambda: (m := storage.get_conversation("c1", 10)) and len(m) == 2 and m)
    assert [message["role"] for message in messages] == ["user", "assistant"]


def test_documents_reach_the_prompt(client):
    chat = sys.modules["chat"]
    contexts = chat.get_local_documents(chat.get_assistant(AID), "FAISS index chunks")
    assert "FILENAME: indexes.md" in contexts["docs_ctx"]


def test_feedback_is_stored(client):
    ask(client, cid="c2").get_data()
    storage = sys.modules["chat"].Storage
    wait_for(lambda: len(storage.get_conversation("c2", 10)) == 2)
    assert client.post("/api/feedback", json={"conversationId": "c2", "index": 1, "feedback": "positive"}).status_code == 200

    def stored():
        row = storage.connection.execute("SELECT feedback FROM messages WHERE cid='c2' AND position=1").fetchone()
        return row and row[0]
    assert wait_for(stored) == "positive"


def test_search_works_with_an_index_of_another_size(client, tmp_path):
    from configuration_app.create_index import Document, embed_texts
    import faiss
    import pickle
    index = faiss.IndexFlatL2(1536)
    index.add(embed_texts(["red apples", "blue boats"], mock=True, mock_dimensions=1536))
    faiss.write_index(index, str(tmp_path / "small.faiss"))
    with open(tmp_path / "small.pkl", "wb") as f:
        pickle.dump([vars(Document(text, "a.txt", 1)) for text in ("red apples", "blue boats")], f)
    found = sys.modules["retriever"].DocumentRetrieverFAISS(tmp_path / "small").similarity_search("boats")
    assert [doc["content"] for doc in found] == ["blue boats", "red apples"]


def test_retries_without_temperature(client):
    from types import SimpleNamespace as NS
    import openai
    provider = importlib.import_module("model_providers.OpenAI")
    calls = []

    class Rejected(openai.BadRequestError):
        __init__ = Exception.__init__

    def create(**request):
        calls.append(request)
        if "temperature" in request:
            raise Rejected("Unsupported parameter: temperature")
        return NS(choices=[NS(message=NS(role="assistant", content="hello"))])

    ai = provider.OpenAIClient(None, argparse.Namespace(mock=True))
    ai.args = argparse.Namespace(mock=False)
    ai.client = NS(chat=NS(completions=NS(create=create)))
    reply = next(ai.chat_completion([{"role": "user", "content": "hi"}], stream=False))
    assert reply["content"] == "hello"
    assert ["temperature" in call for call in calls] == [True, False]

    # The next request leaves it out at once
    next(ai.chat_completion([{"role": "user", "content": "hi"}], stream=False))
    assert ["temperature" in call for call in calls] == [True, False, False]


def test_bad_requests(client):
    assert ask(client, aid="nope").status_code == 404
    assert client.post("/chat", json={}).status_code == 400
    assert client.post("/save_task").status_code == 400
