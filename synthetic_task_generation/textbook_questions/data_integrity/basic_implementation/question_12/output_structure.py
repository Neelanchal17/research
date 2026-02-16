from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # CRC-16 implementation with performance and error detection comparison
