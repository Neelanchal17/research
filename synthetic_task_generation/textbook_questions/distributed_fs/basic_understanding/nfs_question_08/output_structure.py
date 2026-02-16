from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Suggested additional analysis questions for NFS trace analysis
