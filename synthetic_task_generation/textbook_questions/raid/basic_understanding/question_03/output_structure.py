from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Explanation of reverse RAID mapping (physical to logical)
