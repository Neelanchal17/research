from pydantic import BaseModel
from typing import Literal


class Response_structure(BaseModel):
    question_1_answer: Literal["A", "B", "C", "D"]  # What filespan measures
    question_2_answer: Literal["A", "B", "C", "D"]  # Why filespan is high with L=4
    question_3_answer: int  # Filespan calculation (373 - 1 = 372)
    question_4_answer: int  # Number of groups needed with L=100
    question_5_answer: Literal["A", "B", "C", "D"]  # Relationship between L and filespan
    question_6_answer: bool  # True/False: smaller filespan = better performance
    question_7_answer: int  # Address calculation: 5 * 40 + 15 = 215
