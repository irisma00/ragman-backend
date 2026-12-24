import os
from openai import BadRequestError, OpenAI
import datetime
from logger import logger
from utils import get_timestamp

DEFAULT_MODEL = os.getenv('OPENAI_MODEL') or 'gpt-6-luna'

class OpenAIClient:
    def __init__(self, storage, args):
        # Reads OPENAI_API_KEY from the environment. Mock mode needs no key.
        self.client = None if args.mock else OpenAI()
        self.models_without_temperature = set()
        self.storage = storage
        self.args = args

    # Remove all fields other than role, name and content 
    # API DOC: https://platform.openai.com/docs/api-reference/chat/create#chat-create-messages
    def _messages_cleanup(self, messages):
        for message in messages:
            for field in list(message.keys()):
                if field != "role" and field != "content" and field != "name":
                    del message[field]

    def _create(self, **request):
        if request['model'] in self.models_without_temperature:
            del request['temperature']
        try:
            return self.client.chat.completions.create(**request)
        except BadRequestError as e:
            # Some models do not accept a temperature
            if 'temperature' not in str(e):
                raise
            logger.warning(f"{request['model']} does not accept a temperature. Trying again without it.")
            self.models_without_temperature.add(request['model'])
            del request['temperature']
            return self.client.chat.completions.create(**request)

    def chat_completion(self, messages, model=DEFAULT_MODEL, stream=True, 
                        on_entry_func = None,
                        on_word_func = None, 
                        on_exit_func = None,temperature=0.5): 
        if on_entry_func:
            on_entry_func()

        reply = ""
        try:
            if self.args.mock:
                reply = "I'm a supercalifragilisticexpialidocious AI assistant. How can I help? \U0001F60E"
                if stream:
                    yield {'role': 'assistant', 'content': '', 'finish_reason': None}
                    yield {'role': 'assistant', 'content': reply,  'finish_reason': None}
                    yield {'role': 'assistant', 'content': '',  'finish_reason': 'stop'}
                else:
                    reply = {'role': 'assistant', 'content': 'this is a summary'}
                    yield reply
            else:
                self._messages_cleanup(messages)
                response = self._create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    stream=stream,
                )
                if not stream:
                    content = response.choices[0].message.content
                    role = response.choices[0].message.role
                    reply = {'role': role, 'content': content}
                    yield reply
                else:
                    word = ''
                    whitespace = [' ', '\n', '\t']
                    json_object = {'role': None, 'content': None, 'finish_reason': None}
                    for chunk in response:
                        role = chunk.choices[0].delta.role
                        content = chunk.choices[0].delta.content
                        finish_reason = chunk.choices[0].finish_reason

                        if role:
                            json_object.update({'role': role, 'content': content, 'finish_reason': finish_reason})
                            yield json_object

                        if finish_reason:
                            json_object.update({'role': role, 'content': word, 'finish_reason': None})
                            yield json_object
                            json_object.update({'role': role, 'content': '', 'finish_reason': finish_reason})
                            yield json_object


                        if content:
                            reply += content

                            for ch in content:
                                if ch in whitespace:
                                    if on_word_func:
                                        word = on_word_func(word)
                                    json_object.update({'role': role, 'content': word, 'finish_reason': finish_reason})
                                    yield json_object
                                    word = ''
                                word += ch
        except Exception as e:
            logger.error(e)
        finally:
            if on_exit_func:
                on_exit_func(reply)