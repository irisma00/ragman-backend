
from .AbstractStorageManager import AbstractStorageManager
import sqlite3
import os, pathlib, json
from logger import logger
from utils import compare_timestamp

path = pathlib.Path(__file__).parent
DB = path / 'ragman.db'

# Enforce Singleton
def SQLiteStorageManager(args):
    if _SQLiteStorageManager._instance is None:
        _SQLiteStorageManager._instance = _SQLiteStorageManager(args)
    return _SQLiteStorageManager._instance

class _SQLiteStorageManager(AbstractStorageManager):
    _instance = None

    def __init__(self, args):
        super().__init__(args)
        self.create_db_schema()
        self.connection = sqlite3.connect(DB, check_same_thread=False)

    def create_db_schema(self):
        if not os.path.isfile(DB):
            with open(path / 'schema.sql', 'r') as f:
                sql_script = f.read()

            with sqlite3.connect(DB) as connection:
                c = connection.cursor()
                c.executescript(sql_script)
                connection.commit()
                c.close()

    def handle_message(self, aid, cid, position, sender, receiver, ts, message):
        logger.debug(f'{self.name}: Storing message from {sender} to {receiver} pos: {position}')

        c = self.connection.cursor()
        c.execute('INSERT OR IGNORE INTO conversations VALUES (?, ?)', 
                (cid, aid))
        c.execute('INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', 
                (cid, position, sender, receiver, ts, message, None, None, None))
        self.connection.commit()
        c.close()

    def handle_feedback(self, cid, position, feedback):
        logger.debug(f'{self.name}: Storing feedback for message at conversation: {cid}, at position: {position}')
        c = self.connection.cursor()

        c.execute('SELECT MAX(timestamp) AS latest_message FROM messages WHERE cid = ? AND position = ?', (cid, position))
        timestamp = c.fetchone()[0]

        if timestamp:
            c.execute('UPDATE messages SET feedback = ? WHERE cid = ? AND position = ? AND timestamp = ?', (feedback, cid, position, timestamp))
        
        self.connection.commit()
        c.close()

    def handle_feedback_detail(self, cid, position, feedback_tag, feedback_detail):
        logger.debug(f'{self.name}: Storing feedback for message at conversation: {cid}, at position: {position}')
        c = self.connection.cursor()

        c.execute('SELECT MAX(timestamp) AS latest_message FROM messages WHERE cid = ? AND position = ?', (cid, position))
        timestamp = c.fetchone()[0]

        if timestamp:
            c.execute('UPDATE messages SET feedback_tag = ?, feedback_detail = ? WHERE cid = ? AND position = ? AND timestamp = ?', 
                (feedback_tag if feedback_tag else None, feedback_detail if feedback_detail else None, cid, position, timestamp))

        self.connection.commit()
        c.close()

    def handle_summary(self, cid, ts, message):
        logger.debug(f'{self.name}: Storing summary...')

        c = self.connection.cursor()
        c.execute('INSERT INTO summaries VALUES (?, ?, ?)',
                (cid, ts, message))
        self.connection.commit()
        c.close()

    def shutdown(self):
        logger.debug(f'{self.name}: shutting down...')
        self.connection.close()

    # be aware: return message include timestamp field
    def get_conversation(self, cid, max_position, starting_at_time=None):
        logger.debug(f'{self.name}: Getting conversation {cid} at max_position: {max_position}')

        c = self.connection.cursor()
        c.row_factory = lambda cursor, row: {'role': row[0], 'position': row[1], 'content': row[2], 'timestamp': row[3]}
        
        query = ""
        if not starting_at_time:
            query = """SELECT sender, position, message, MAX(timestamp) FROM messages 
                        WHERE cid=? AND position>=0 AND position<?
                        GROUP BY position ORDER BY timestamp
                    """
            c.execute(query, (cid, max_position,))
        else:
            query = """SELECT sender, position, message, MAX(timestamp) FROM messages 
                        WHERE cid=? AND position>=0 AND position<?
                        AND timestamp>?
                        GROUP BY position ORDER BY timestamp
                    """
            c.execute(query, (cid, max_position, starting_at_time,))

        messages = c.fetchall()
        c.close()

        # A little bit of clean up because there may be older messages
        # with higher positions. This happens when the previous thread was long
        # and then the user deleted all its messages and started again.
        min_pos_index = 0
        if len(messages) > 0:
            min_pos = 1000000000
            # Let's look for the index of the message in smallest position.
            # The smallest position is typically 0, but sometimes the DB may get out of sync
            # with conversations stored in the browser, so we need to account for that
            # corner case where the smallest position is not 0.
            for n, message in enumerate(messages):
#                logger.debug(f'message position @ {n}: {message["position"]}')
                if message['position'] < min_pos:
                    min_pos = message['position'] 
                    min_pos_index = n
        
            #logger.debug(f'min_position: {min_pos} min_position_index: {min_pos_index}')

        messages = messages[min_pos_index:]
#        for m in messages:
#            logger.debug(f'--DB-- {m}')
        return messages

    # be aware: return [{'role': role, 'content': content, 'timestamp': timestamp}]
    def get_summarized_conversation(self, cid, max_position):
        logger.debug(f'{self.name}: Getting summary for {cid} at max position: {max_position}')

        c = self.connection.cursor()
        c.row_factory = lambda cursor, row: {'role': 'system', 'content': row[0], 'timestamp': row[1]}

        query = """SELECT message, timestamp FROM summaries 
                    WHERE cid=? ORDER BY timestamp DESC LIMIT 1
                """
        c.execute(query, (cid,))
        summary = c.fetchall()
        c.close()

        logger.debug(f"summary: {summary}")
        res = []

        if summary:
            timestamp = summary[0]['timestamp']
            conversation = self.get_conversation(cid, max_position, timestamp)
            res = summary + conversation
        else:
            res += self.get_conversation(cid, max_position)

        return res

