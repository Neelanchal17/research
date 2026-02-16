from pydantic import BaseModel


class Response_structure(BaseModel):
    fletcher_a_1: int  # Fletcher 'a' for Data Set A [0, 1, 2, 3]
    fletcher_b_1: int  # Fletcher 'b' for Data Set A [0, 1, 2, 3]
    fletcher_a_2: int  # Fletcher 'a' for Data Set B [255, 1, 2, 3]
    fletcher_b_2: int  # Fletcher 'b' for Data Set B [255, 1, 2, 3]
    are_equal: bool  # True if Fletcher checksums are equal
    answer: str  # Single letter answer: A, B, C, or D
