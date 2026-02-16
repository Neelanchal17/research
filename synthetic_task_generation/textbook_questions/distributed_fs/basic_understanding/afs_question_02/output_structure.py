from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Explanation of when callbacks occur and the precise conditions for callbacks
