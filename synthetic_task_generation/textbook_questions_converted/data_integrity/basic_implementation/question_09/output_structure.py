from pydantic import BaseModel


class Response_structure(BaseModel):
    checksum_abcd: int  # XOR checksum for "ABCD"
    checksum_abce: int  # XOR checksum for "ABCE"
    checksum_aabb: int  # XOR checksum for "AABB"
    answer: str  # Single letter answer: A, B, C, or D for fopen mode
