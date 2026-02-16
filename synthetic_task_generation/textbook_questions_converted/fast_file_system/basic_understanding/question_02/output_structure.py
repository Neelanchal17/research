from pydantic import BaseModel
from typing import Literal


class Response_structure(BaseModel):
    question_1_answer: int  # Number of cylinder groups containing file /a's data
    question_2_answer: int  # Number of data blocks in group 0
    question_3_answer: int  # Number of data blocks in group 1
    question_4_answer: Literal["A", "B", "C", "D"]  # Comparison with L=4
    question_5_answer: bool  # True/False: all 40 blocks fit in one group
