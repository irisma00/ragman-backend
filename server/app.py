from dotenv import load_dotenv
load_dotenv()

from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from models import models
from chat import initialize_chat, process_chat_request
from feedback import initialize_feedback, process_feedback_request, process_feedback_detail_request
from assistants import get_assistant, get_assistant_properties_list
from logger import logger
import argparse

args = None
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes


@app.route('/save_task', methods=['POST'])
def save_task():
    logger.debug(f'content file is: {request.files}')

    if not request.files:
        logger.debug("- - - - - - - - - - - - - - - - - - - - - - - - -")
        logger.debug("No data is parsed") 

    if 'document' not in request.files or 'datas' not in request.files:
        return Response('missing document or datas', status=400)

    file = request.files['document']
    data = request.files['datas']

    return Response('succeed', status=200, content_type='multipart/form-data')


@app.route('/models', methods=['GET'])
def get_models():
    try:
        logger.debug("get models was called")

        model_s = models
        response = jsonify({
            "data": model_s,
            "status": 200
        })

        return response
    except Exception as error:
        logger.debug(error)
        response = {
            'error': 'Internal Server Error',
            "status": 500
        }
        return response


@app.route('/assistants', methods=['GET'])
def get_assistants():
    try:
        logger.debug("get assistants was called")

        properties = get_assistant_properties_list()
        response = jsonify({
            "data": properties,
            "status": 200
        })

        return response
    except Exception as error:
        logger.debug(error)
        response = {
            'error': 'Internal Server Error',
            "status": 500
        }
        return response


@app.route('/chat', methods=['POST'])
def post_chat():
    data = request.get_json()

    if not data or 'message' not in data or 'position' not in data:
        logger.debug("Chat: No data in new message request")
        return Response('{}', status=400, content_type='application/json')

    # process_chat_request is a generator, so check the assistant before it starts
    if get_assistant(data.get('aid')) is None:
        logger.warning(f"No such assistant {data.get('aid')}")
        return Response('{}', status=404, content_type='application/json')

    response = process_chat_request(data)

    logger.debug("Chat: End of request")

    return Response(response, status=200, content_type='text/event-stream')


@app.route('/api/feedback', methods=['POST'])
def handle_feedback():
    data = request.get_json()

    if data:
        process_feedback_request(data)

    return jsonify({"success": True})


@app.route('/api/feedback-detail', methods=['POST'])
def handle_feedback_detail():
    data = request.get_json()

    if data:
        process_feedback_detail_request(data)

    return jsonify({"success": True})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--debug", help="Run Flask in debug mode (never on a public server)", 
                        action="store_true")
    parser.add_argument("-m", "--mock", help="Mock calls to OpenAI for testing/development", 
                        action="store_true")
    parser.add_argument("-p", "--port", help="Port to run this backend on (between 0-65535)", 
                        action="store", type=int, default=5000)
    parser.add_argument("-st", "--sthreads", help="Number of summarizer threads (default 2, max 10)", 
                        action="store", type=int, default=2, choices=range(1,11))
    args = parser.parse_args()

    if args.mock:
        logger.debug("Mock ON")

    initialize_chat(args)
    initialize_feedback(args)
    app.run(debug=args.debug, threaded=True, port=args.port)