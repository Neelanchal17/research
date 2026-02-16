from pydantic import BaseModel
from typing import Literal


class Response_structure(BaseModel):
    question_1_answer: Literal["A", "B", "C", "D"]  # What -C 2 flag does
    question_2_answer: bool  # True/False: single-block gaps filled first
    question_3_answer: int  # Number of single-block gaps left unfilled
    question_4_answer: Literal["A", "B", "C", "D"]  # Benefit of contiguous allocation
    question_5_answer: Literal["A", "B", "C", "D"]  # Tradeoff of high -C value
    question_6_answer: bool  # True/False: better sequential read performance with -C 2
