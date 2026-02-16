from pydantic import BaseModel

class Response_structure(BaseModel):
    """Structure for C code implementation of ext4 intent log for multi-step operations."""
    code: str  # C code implementing il_init, il_begin_intent, il_add_step, il_complete_step, il_complete_intent, il_recover functions
