from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Two different data sets with same XOR checksum and explanation of when this occurs
