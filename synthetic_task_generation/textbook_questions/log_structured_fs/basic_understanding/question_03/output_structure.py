from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Explanation of how to predict final state from commands
