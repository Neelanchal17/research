from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Description of FFS allocation policy for manyfiles
