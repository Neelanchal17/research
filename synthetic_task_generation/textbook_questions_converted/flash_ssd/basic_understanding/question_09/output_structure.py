from pydantic import BaseModel

class Response_structure(BaseModel):
    part_a: int    # Writes to hot addresses
    part_b: float  # Average writes per hot address
    part_c: str    # Single letter: A, B, C, or D
    part_d: bool   # Hot/cold separation reduces WA
