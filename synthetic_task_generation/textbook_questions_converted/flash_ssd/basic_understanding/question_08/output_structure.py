from pydantic import BaseModel

class Response_structure(BaseModel):
    part_a: int    # Total GC copy writes
    part_b: int    # Total physical writes
    part_c: float  # Write amplification factor
    part_d: int    # Number of block erases
