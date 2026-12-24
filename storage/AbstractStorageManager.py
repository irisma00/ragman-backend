
from collections.abc import Callable
from threading import Thread
from queue import Queue
from abc import ABCMeta, abstractmethod
from logger import logger
from utils import flatten

class AbstractStorageManager(Thread, metaclass=ABCMeta):
    def __init__(self, args):
        super().__init__(name="StorageDaemon", daemon=True)
        self.args = args
        self.queue = Queue()
        self.start()

    def enqueue(self, task):
        self.queue.put(task)
        
    def run(self):
        logger.debug(f'{self.name} running...')
        try:
            while True:
                task = self.queue.get()
                try:
                    type = task[0]                    
                    if type == "chat_message":
                        aid, cid, position, sender, receiver, ts, message = task[1], task[2], task[3], task[4], task[5], task[6], task[7]

                        if isinstance(message, list):
                            message = flatten(message)

                        self.handle_message(aid, cid, position, sender, receiver, ts, message)
                    elif type == "summary":
                        cid, ts, message = task[1], task[2], task[3]

                        self.handle_summary(cid, ts, message)
                    elif type == "feedback":
                        cid, position, feedback = task[1], task[2], task[3]

                        self.handle_feedback(cid, position, feedback)
                    elif type == "feedback_detail":
                        cid, position, feedback_tag, feedback_detail = task[1], task[2], task[3], task[4]
                        logger.debug(f'tag:{feedback_tag}, detail:{feedback_detail}')
                        self.handle_feedback_detail(cid, position, feedback_tag, feedback_detail)
                    else:
                        logger.debug(f'[Storage]: Unknown task type {type}')
                except Exception as e:
                    logger.debug(f'{self.name}: Something went wrong:\n' + str(e))
        except (KeyboardInterrupt, SystemExit):
            self.shutdown()

    @abstractmethod
    def handle_message(self, aid, cid, position, sender, receiver, ts, message):
        raise NotImplementedError()
    
    @abstractmethod
    def handle_feedback(self, cid, position, feedback):
        raise NotImplementedError()
    
    @abstractmethod
    def handle_feedback_detail(self, cid, position, feedback_tag, feedback_detail):
        raise NotImplementedError()
    
    @abstractmethod
    def handle_summary(self, cid, ts, message):
        raise NotImplementedError()
    
    @abstractmethod
    def shutdown(self):
        raise NotImplementedError()
    
    @abstractmethod
    def get_conversation(self, cid, max_position, starting_at_time=None):
        raise NotImplementedError()

    @abstractmethod
    def get_summarized_conversation(self, cid, max_position):
        raise NotImplementedError()
