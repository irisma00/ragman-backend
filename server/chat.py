import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from storage.SQLiteStorageManager import SQLiteStorageManager
from model_providers.OpenAI import OpenAIClient
import json
import copy
import retriever as retriever_module
from logger import logger
from assistants import get_assistant
from summarizer import Summarizer
from utils import get_timestamp

# Initialize the chat feature
def initialize_chat(args):
    global Storage, ModelProvider, SummaryProvider, Args
    Args = args
    retriever_module.MOCK = args.mock
    Storage = SQLiteStorageManager(Args) 
    ModelProvider = OpenAIClient(Storage, Args)
    SummaryProvider = Summarizer(Storage, ModelProvider, Args) 
    

def search(question, retriever):
    # Find similar documents and their scores
    # Returns a list [{'filename':..., 'page':..., 'content':..., 'score':...}, ...]
    similar_documents = retriever.similarity_search(question, k=4)

    formatted_content = "\n".join(
        f"\n[DOCUMENT_{i}]\n" +
        "\n".join(f"{key.upper()}: {value}" for key, value in doc.items() if key != 'content' and key != 'score') +
        f"\nCONTENT:\n{doc['content']}\n"
        for i, doc in enumerate(similar_documents)
    )
    
    return formatted_content


def get_local_documents(assistant, question):
    contexts = {}
    for index_name in assistant.retrievers:
        contexts[index_name + "_ctx"] = search(question, assistant.retrievers[index_name])
    return contexts


def do_answer(assistant, cid, input_from_user, local_contexts, conversation):
    username = assistant.prompts[0]["user_name"].replace(" ", "_")
    
    messages = copy.deepcopy(assistant.prompts[0]["pre_messages"]) if "pre_messages" in assistant.prompts[0] else ""
    messages += conversation 
    messages += [{"role" : "user", "name" : username, "content": input_from_user}] 
    messages += copy.deepcopy(assistant.prompts[0]["post_messages"]) if "post_messages" in assistant.prompts[0] else ""   

    #logger.debug(f' * * * * \n{messages}\n')
    for m in messages:
        # Replace the {placeholders} with the proper context from the given dictionary
        try:
            m["content"] = m["content"].format(**local_contexts)
        except (KeyError, ValueError) as e:
            # Move on, nothing to see here (lots of things in curly brackets)
            pass
    
    logger.debug(f"call chat: {get_timestamp()}")
    answer = ModelProvider.chat_completion(messages,temperature=assistant.properties["temperature"],
                                           on_entry_func=lambda : Storage.enqueue(("chat_message", assistant.aid, cid, -1, "assistant", "llm", get_timestamp(), messages)),
                                           on_exit_func=lambda reply: Storage.enqueue(("chat_message", assistant.aid, cid, -1, "llm", "assistant", get_timestamp(), reply)))
    
    for json_object in answer:
        yield json_object


def rag(assistant, cid, latest_message, conversation):
    input_from_user = latest_message['content']
    local_contexts = get_local_documents(assistant, input_from_user)

    answer = do_answer(assistant, cid, input_from_user, local_contexts, conversation)

    for json_object in answer:
        yield json_object


def process_chat_request(data):

    aid = data['aid'] if 'aid' in data else -1
    cid = data['cid'] if 'cid' in data else -1

    assistant = get_assistant(aid)
    if assistant is None:
        logger.warning(f'No such assistant {aid}')
        return None
    
    logger.debug(f"data: {data}")
    latest_message = data['message']
    position = data['position']

    conversation = Storage.get_summarized_conversation(cid, position)
    # logger.debug(f'Position: {position} Length of conversation: {len(conversation)}')

    content = latest_message['content'] if 'content' in latest_message else ''
    
    Storage.enqueue(("chat_message", aid, cid, position, "user", "assistant", get_timestamp(), content))
    
    # this communicates with assistant to llm and llm to assistant (the -1 position values)
    response = rag(assistant, cid, latest_message, conversation) 

    message = ''
    for json_object in response:
        word = json_object.get('content')
        if word:
            message += word
        txt = 'data: ' + json.dumps(json_object) + '\n\n'
        yield txt.encode()

    Storage.enqueue(("chat_message", aid, cid, position+1, "assistant", "user", get_timestamp(), message))

    SummaryProvider.maybe_summarize(cid, position)
