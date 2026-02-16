from pydantic import BaseModel
from typing import Literal


class Response_structure(BaseModel):
    question_1_answer: Literal["A", "B", "C", "D"]  # Number of cylinder groups containing file /a's data
    question_2_answer: int  # Number of blocks placed in each group before moving to next
    question_3_answer: Literal["A", "B", "C", "D"]  # Purpose of large file exception
    question_4_answer: int  # Number of data blocks placed in group 0
