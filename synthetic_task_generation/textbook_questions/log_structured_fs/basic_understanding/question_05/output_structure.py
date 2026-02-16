from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Analysis of block liveness after multiple writes
