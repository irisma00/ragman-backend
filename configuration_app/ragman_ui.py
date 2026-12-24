import json
import os

import requests
import streamlit as st

api_url = os.getenv("RAGMAN_API_URL", "http://127.0.0.1:5000") + "/save_task"


def form():
    role_list = ['teaching assistant']
    with st.form(key='Form1'):
        role = st.selectbox('Choose a role', role_list)
        class_name = st.text_input(label='Class Name')
        assignment_name = st.text_input(label='Assignment Name')
        assignment_goal = st.text_input(label='Assignment Goal')
        assignment_description = st.text_input(label='Assignment Description')
        uploaded_file = st.file_uploader("Choose a ZIP file", type="zip")
        submit = st.form_submit_button(label='Submit')

        if submit:
            if role and uploaded_file:
                data = {
                    "role": role,
                    "class_name": class_name,
                    "assignment_name": assignment_name,
                    "assignment_goal": assignment_goal,
                    "assignment_description": assignment_description

                }
                data = json.dumps(data)

                files = [
                    ('document', (uploaded_file.name,uploaded_file, 'application/zip')),
                    ('datas', ('datas', data, 'application/json'))
                ]
                try:
                    response = requests.post(api_url, files=files, timeout=60)
                    response.raise_for_status()
                    st.success("The server received the data")
                except requests.RequestException as error:
                    st.error(f'Could not send the data to {api_url}: {error}')
            else:
                st.error('Please upload the zip file')


# Call the form function
form()
