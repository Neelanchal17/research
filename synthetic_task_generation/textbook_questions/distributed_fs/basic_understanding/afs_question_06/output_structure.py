from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Analysis of write-write conflicts and what determines the final value
