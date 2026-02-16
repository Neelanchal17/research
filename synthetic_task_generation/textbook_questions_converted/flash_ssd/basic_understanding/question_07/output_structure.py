from pydantic import BaseModel

class Response_structure(BaseModel):
    part_a: str  # Single letter: A, B, C, or D
    part_b: str  # Single letter: A, B, C, or D
    part_c: int  # Blocks in use after GC
    part_d: bool  # Can a block with 0 stale pages be GC'd
