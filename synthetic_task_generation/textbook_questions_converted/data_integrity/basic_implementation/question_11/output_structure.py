from pydantic import BaseModel


class Response_structure(BaseModel):
    fletcher_time_seconds: float  # Approximate time for Fletcher on 1GB file
    num_blocks: int  # Number of 4KB blocks in 100MB file
    xor_possible_values: int  # Number of unique XOR checksum values (8-bit)
    fletcher_possible_values: int  # Number of unique Fletcher (a,b) pairs
    answer: str  # Single letter answer: A, B, C, or D
