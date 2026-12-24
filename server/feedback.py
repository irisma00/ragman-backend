import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from storage.SQLiteStorageManager import SQLiteStorageManager
from model_providers.OpenAI import OpenAIClient
import json
import copy
from logger import logger
from assistants import get_assistant
from summarizer import Summarizer
from utils import get_timestamp


# Initialize the feedback feature
def initialize_feedback(args):
    global Storage, ModelProvider, SummaryProvider, Args
    Args = args
    Storage = SQLiteStorageManager(Args) 
    ModelProvider = OpenAIClient(Storage, Args)
    SummaryProvider = Summarizer(Storage, ModelProvider, Args) 


def process_feedback_request(data):
    """ responsible for processing the feedback rating (positive or negative) """
    cid = data['conversationId'] if 'conversationId' in data else -1
    position = data['index'] if 'index' in data else -1
    feedback = data['feedback']

    logger.debug(f"Feedback received for message at conversation: {cid}, at position: {position}, feedback={feedback}")

    Storage.enqueue(("feedback", cid, position, feedback))


def process_feedback_detail_request(data):
    """ responsible for processing the feedback details (the user's comments) """
    cid = data['conversationId'] if 'conversationId' in data else -1
    position = data['index'] if 'index' in data else -1

    feedback_tag = ""
    feedback_detail = ""

    if 'feedback' in data:
        feedback_tag = data['feedback']
    if 'comment' in data:
        feedback_detail = data['comment']

    logger.debug(f"Feedback received for message at conversation: {cid}, at position: {position},feedback_tag={feedback_tag} and feedback_detail={feedback_detail}")

    Storage.enqueue(("feedback_detail", cid, position, feedback_tag, feedback_detail))
