import logging
from pathlib import Path


file = Path(f'./logs/ragman-config.log')
file.parent.mkdir(parents=True, exist_ok=True)
message_fmt = '%(asctime)s %(levelname)s [%(filename)s]: %(message)s'
date_fmt = '%m-%d-%Y %H:%M:%S'

logger = logging.getLogger('ragman')
logger.setLevel(logging.DEBUG);

formatter = logging.Formatter(fmt=message_fmt, datefmt=date_fmt)

file_handler = logging.FileHandler(filename=file, mode='a+')
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(formatter)

stream_handler = logging.StreamHandler()
stream_handler.setLevel(logging.DEBUG)
stream_handler.setFormatter(formatter)

logger.addHandler(file_handler)
logger.addHandler(stream_handler)