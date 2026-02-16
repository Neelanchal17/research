from pydantic import BaseModel

class Response_structure(BaseModel):
    part_a: int  # Blocks in use after step 1
    part_b: int  # Live pages after step 2
    part_c: bool  # Can step 2 complete without GC
    part_d: int  # Minimum blocks needed for all operations
