from pydantic import BaseModel
from typing import Literal


class Response_structure(BaseModel):
    question_1_answer: Literal["A", "B", "C", "D"]  # What -A 2 flag changes
    question_2_answer: int  # Decrease in average dirspan (rounded)
    question_3_answer: Literal["A", "B", "C", "D"]  # Why -A 2 improves dirspan
    question_4_answer: bool  # True/False: directories spread but files in consecutive groups
    question_5_answer: Literal["A", "B", "C", "D"]  # Key benefit of -A 2
