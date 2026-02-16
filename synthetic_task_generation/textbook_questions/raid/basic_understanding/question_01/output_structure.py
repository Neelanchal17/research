from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Explanation of RAID mappings for levels 0, 1, 4, 5
