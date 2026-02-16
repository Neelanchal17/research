from pydantic import BaseModel
from typing import List

class Response_structure(BaseModel):
    part_a: List[int]  # List of operation numbers (1-5) that succeed
    part_b: str  # Single character data returned by read(10)
    part_c: int  # Count of readable logical addresses
