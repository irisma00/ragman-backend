from pathlib import Path
import os
import json

from logger import logger
from retriever import DEFAULT_EMBEDDING_MODEL, DocumentRetrieverFAISS

ASSISTANTS_PATH = Path(__file__).resolve().parents[1] / "assistants"

class Assistant:
    def __init__(self, aid, path, properties):
        self.aid = aid
        self.path = path
        self.properties = properties
        self.prompts = None
        self.retrievers = {}

        # Load the prompts
        try:
            with open(self.path / "prompts.json") as js:
                prompts = json.load(js)["prompts"]
                self.set_prompts(prompts)
        except IOError as e:
            logger.warning(e)

        # Find the indexes
        indexes = []
        try:
            indexes = [Path(f).stem for f in os.listdir(self.path / "faiss_index") 
                         if os.path.isfile(self.path / "faiss_index" / f) and f.endswith("pkl")]
            logger.debug(f'Indexes: {indexes}')
        except IOError as e:
            logger.warning(e)

        if not indexes:
            logger.warning(f'{path.name} has no index. Create one with configuration_app/create_index.py')

        # Instantiate the retrievers
        embedding_model = properties.get("embedding_model", DEFAULT_EMBEDDING_MODEL)
        for idx in indexes:
            self.retrievers[idx] = DocumentRetrieverFAISS(path / "faiss_index" / idx, embedding_model)

    def set_prompts (self, prompts):
        # content fields are arrays of lines. We need to join them on \n
        for p in prompts:
            for key in p:
                if "messages" in key:
                    for m in p[key]:
                        if "content" in m:
                            m["content"] = '\n'.join(m["content"])
        self.prompts = prompts

assistants = {}
properties_list = []

if Path(ASSISTANTS_PATH).is_dir():
    paths = [f.path for f in os.scandir(ASSISTANTS_PATH) if f.is_dir()]
    for p in paths:
        assistant = None
        try:
            with open(Path(p) / "properties.json") as js:
                properties = json.load(js)
                aid = properties['aid']
                if 'status' in properties and properties['status'] == 'active':
                    assistant = Assistant(aid, Path(p), properties)
                    assistants[aid] = assistant
                    properties_list.append(properties)
                    logger.info(f'Adding assistant {properties["name"]}')
                else:
                    logger.info(f'Skipping inactive assistant {properties["name"]}')
                if not 'temperature' in properties:
                    properties['temperature'] = 0.5
        except IOError as e:
            logger.warning(e)
            continue
else:
    logger.warning(f'{ASSISTANTS_PATH} does not exist')

def get_assistant(aid):
    return assistants[aid] if aid in assistants else None
        
def get_assistant_properties_list():
    return properties_list