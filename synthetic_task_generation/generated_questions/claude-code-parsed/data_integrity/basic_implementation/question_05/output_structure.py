from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for feature design response for integrity monitoring dashboard."""
    code: str  # Design response covering metrics, actionable insights, health scoring, and alert management
