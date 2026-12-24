import datetime
from logger import logger

def flatten(messages):
    msg = ""
    for m in messages:
        msg += m['role'].upper() + " / " 
        msg += m['name'] if 'name' in m else ''
        msg += "\n\n" + m['content'] + "\n\n"
    return msg

def get_timestamp():
    current_time = datetime.datetime.now()
    return str(current_time)

# return 0 if same, 1 if timestamp1 > timestamp2, -1 if timestamp1 < timestamp2
def compare_timestamp(timestamp1, timestamp2):
    time_format = "%Y-%m-%d %H:%M:%S.%f"
    date_time1 = datetime.datetime.strptime(timestamp1, time_format)
    date_time2 = datetime.datetime.strptime(timestamp2, time_format)
    second1 = date_time1.timestamp() * 1000000
    second2 = date_time2.timestamp() * 1000000
    if second1 > second2:
        return 1
    elif second1 < second2:
        return -1
    else:
        return 0
