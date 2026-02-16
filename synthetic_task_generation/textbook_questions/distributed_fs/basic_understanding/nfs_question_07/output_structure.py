from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: (
        str  # Analysis of request retries in the trace, including detection methodology
    )
