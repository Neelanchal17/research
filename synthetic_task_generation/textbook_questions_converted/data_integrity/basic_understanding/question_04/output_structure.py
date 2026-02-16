from pydantic import BaseModel


class Response_structure(BaseModel):
    additive_checksum: int  # Additive checksum for [1, 2, 3, 4]
    xor_checksum: int  # XOR checksum for [1, 2, 3, 4]
    answer: str  # Single letter answer: A, B, C, or D
