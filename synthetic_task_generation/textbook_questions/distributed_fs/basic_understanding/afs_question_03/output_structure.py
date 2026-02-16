from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Explanation of cache state transitions and how to predict them
