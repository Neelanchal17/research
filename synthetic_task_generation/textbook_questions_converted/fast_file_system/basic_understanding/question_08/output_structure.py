from pydantic import BaseModel
from typing import Literal


class Response_structure(BaseModel):
    question_1_answer: Literal["A", "B", "C", "D"]  # What happens to file /i's blocks
    question_2_answer: bool  # True/False: blocks are stored contiguously
    question_3_answer: Literal["A", "B", "C", "D"]  # Why checkerboard pattern is problematic
    question_4_answer: int  # Position of file /i's 5th block
    question_5_answer: Literal["A", "B", "C", "D"]  # Why fragmentation causes problems within group
