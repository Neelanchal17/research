from pydantic import BaseModel
from typing import Literal


class Response_structure(BaseModel):
    question_1_answer: Literal["A", "B", "C", "D"]  # What happens when group runs out of inodes
    question_2_answer: int  # Number of files that can be placed in group 0 (with 5 inodes)
    question_3_answer: int  # Factor increase in average dirspan (rounded)
    question_4_answer: bool  # True/False: reducing inode table size improves locality
    question_5_answer: Literal["A", "B", "C", "D"]  # Why dirspan increases with smaller inode table
