from queue import Queue
from threading import Thread, current_thread
from logger import logger
from utils import flatten
import tiktoken

# Singleton
def Summarizer(storage, modelProvider, args):
    if _Summarizer._instance is None: 
        _Summarizer._instance = _Summarizer(storage, modelProvider, args)
    return _Summarizer._instance
        
class _Summarizer():
    _instance = None

    def __init__(self, storage, modelProvider, args):
        logger.debug('_Summarizer instance created')
        self.storage = storage
        self.modelProvider = modelProvider
        self.queue = Queue()
        self.args = args
        [Thread(target = self._do_summary, name="SummarizationWorker_" + str(n), daemon=True).start() 
         for n in range(args.sthreads)]

    # Public interface. 
    def maybe_summarize(self, cid, max_position):
        self.queue.put((cid, max_position))
        # returns void

    # The worker functions
    def _do_summary(self):
        logger.info(f'{current_thread().name}: starting...')
        try:
            while True:
                cid, max_position = self.queue.get()
                conversation = self.storage.get_summarized_conversation(cid, max_position)
                # logger.debug(f"conversation: {conversation}")

                # would be [] for the first user prompt
                if conversation:
                    timestamp = conversation[-1].get("timestamp")
                    encoding = tiktoken.get_encoding("cl100k_base")
                    tokens_count = 0

                    for message in conversation:
                        tokens_count += len(encoding.encode(message["content"]))
                    # logger.debug(f"tokens_count: {tokens_count}")
                        
                    if tokens_count > 4000:
                        msg = flatten(conversation)
                        system_content = "You are a helpful assistant."
                        user_content = f'''
                            # Briefly summarize the following conversation: \n\n
                            {msg}
                        '''
                        system = {"role":"system", "content": system_content}
                        user = {"role": "user", "content": user_content}
                        query = [system, user]
                        response = next(self.modelProvider.chat_completion(messages=query, stream=False,
                                                                    on_exit_func = lambda reply: self.storage.enqueue(('summary', cid, timestamp, reply['content']))))
                        # logger.debug(f"reply: {response}")
                
        except KeyboardInterrupt:
            self.shutdown()

    def shutdown(self):
        logger.info(f'{current_thread().name}: shutting down...')
