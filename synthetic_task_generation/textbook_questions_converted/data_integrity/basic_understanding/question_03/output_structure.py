from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Single letter answer: A, B, C, or D
    additive_checksum: int  # Additive checksum for [4, 0, 0, 0]
    xor_checksum: int  # XOR checksum for [4, 0, 0, 0]
