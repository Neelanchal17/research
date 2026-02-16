from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Two different data sets with same additive checksum and explanation of when this occurs
