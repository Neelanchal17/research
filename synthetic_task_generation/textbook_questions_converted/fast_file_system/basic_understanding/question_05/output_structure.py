from pydantic import BaseModel
from typing import Literal


class Response_structure(BaseModel):
    question_1_answer: Literal["A", "B", "C", "D"]  # What dirspan measures
    question_2_answer: str  # Directory with smallest dirspan (/j, /, or /t)
    question_3_answer: Literal["A", "B", "C", "D"]  # Why smaller dirspan is better
    question_4_answer: bool  # True/False: FFS achieves good dirspan via same-group placement
    question_5_answer: Literal["A", "B", "C", "D"]  # What happens if scattered across groups
