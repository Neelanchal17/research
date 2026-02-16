from pydantic import BaseModel

class Response_structure(BaseModel):
    part_a: int    # Block erases for direct-mapped rewrites
    part_b: int    # Total physical writes for log-structured
    part_c: float  # Write amplification for log-structured
    part_d: str    # Single letter: A, B, C, or D
