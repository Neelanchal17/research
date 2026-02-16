from pydantic import BaseModel


class Response_structure(BaseModel):
    checksum_a: int  # Additive checksum for Data Set A [1, 2, 3, 4]
    checksum_b: int  # Additive checksum for Data Set B [4, 3, 2, 1]
    are_equal: bool  # True if checksums are equal, False otherwise
    answer: str  # Single letter answer: A, B, C, or D
