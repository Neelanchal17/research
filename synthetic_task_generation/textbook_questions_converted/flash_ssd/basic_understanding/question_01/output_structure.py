from pydantic import BaseModel

class Response_structure(BaseModel):
    part_a: int  # Physical page containing current data for logical address 5
    part_b: int  # Number of stale (dead) pages
    part_c: int  # Next write pointer position
