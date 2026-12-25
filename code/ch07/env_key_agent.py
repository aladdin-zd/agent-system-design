import os


# Counter-example: the key lives in heap memory for the whole session
class AgentSession:
    def __init__(self):
        # Plain-text secret sits in heap RAM for hours or days
        self.api_key = os.environ.get("API_KEY")
