from pydantic import BaseModel


class Response_structure(BaseModel):
    client_b_percent: float  # Percentage of operations from Client B
    top2_percent: float  # Combined percentage from top 2 clients
    is_skewed: int  # 1 if skewed, 0 if balanced
