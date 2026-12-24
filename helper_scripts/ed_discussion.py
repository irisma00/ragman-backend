# An API token allows programmable access to your Ed account.

# Security
# Treat your API token as your password. Anyone that obtains the token can login as you.

# Ed API
# Ed APIs are provided as is and may change without notice.

# Your current API server is https://us.edstem.org/api

# Once you have obtained an API token, you can then call the various APIs providing the token in the Authorization: Bearer <token> HTTP header.

# API Documentation
# GET https://us.edstem.org/api/user

# Use this route to fetch user information, and courses the user is enrolled in

# Response
# {
#     "courses": [{
#         "course": course information,
#         "role": course role,
#     }],

#     "realms": [{
#         realm information,
#     }],

#     "user": {
#         "email": email,
#         "name": name,
#     }
# }

# Python sample
# $ python ed.py "https://us.edstem.org/api" token
#!/usr/bin/env python3

import sys, os, time
import requests
from dotenv import load_dotenv


load_dotenv()
ED_DISCUSSION_KEY = os.getenv('ED_DISCUSSION_KEY')


def request(method, url, **kwargs):
    status = ''
    body = ''

    try:
        r = requests.request(method, url, **kwargs)
        status = r.status_code
        body = r.text

        if 200 <= r.status_code <= 299:
            return r
        else:
            raise Exception('Bad status code: ', status)

    except Exception as e:
        print('Request failed')
        print(f'Status: {status}')
        print(f'URL: {url}')
        print(f'Body: {body}')
        status = str(e)

        raise e


def main():
    ed_host = "https://us.edstem.org/api"
    token = ED_DISCUSSION_KEY

    r = request('GET', ed_host + '/user',
                headers={'Authorization': 'Bearer ' + token})
    u = r.json()

    courses  = u['courses']
    print('Logged in as', u['user']['email'])

    

    for course in courses:
        print(f"Course: {course['course']}, Role: {course['role']}")


if __name__ == '__main__':
    main()
