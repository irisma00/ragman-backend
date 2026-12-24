# Assistants

An assistant is a folder inside `assistants`. The folder name is the assistant id.

The file `properties.json` holds the id (`aid`), name, role, status and temperature. The server loads an assistant
only when its status is `active`.

The file `prompts.json` holds the messages sent to the model before and after the conversation. A placeholder such as
`{docs_ctx}` is replaced with the text found in the index called `docs`.
