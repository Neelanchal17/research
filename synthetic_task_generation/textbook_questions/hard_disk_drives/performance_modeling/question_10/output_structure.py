from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Example showing greedy is not optimal and explanation
