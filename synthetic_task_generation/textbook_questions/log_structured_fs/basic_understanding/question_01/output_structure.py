from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Explanation of how to infer commands and determine liveness
