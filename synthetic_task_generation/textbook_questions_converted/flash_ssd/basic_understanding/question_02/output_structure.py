from pydantic import BaseModel

class Response_structure(BaseModel):
    part_a: str  # State of page 0: "I", "E", or "V"
    part_b: str  # State of page 3: "I", "E", or "V"
    part_c: int  # Number of pages in Valid state
    part_d: bool  # True/False: Page 0 contains live data for logical 10
