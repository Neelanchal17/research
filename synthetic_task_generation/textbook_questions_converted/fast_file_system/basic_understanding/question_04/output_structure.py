from pydantic import BaseModel
from typing import Literal


class Response_structure(BaseModel):
    question_1_answer: Literal["A", "B", "C", "D"]  # Where files /a-/i inodes are placed
    question_2_answer: Literal["A", "B", "C", "D"]  # Policy for directory /j placement
    question_3_answer: bool  # True/False: files in /j placed in same group as /j
    question_4_answer: Literal["A", "B", "C", "D"]  # Benefit of placing files near parent
    question_5_answer: Literal["A", "B", "C", "D"]  # Why directories go to group with most free inodes
