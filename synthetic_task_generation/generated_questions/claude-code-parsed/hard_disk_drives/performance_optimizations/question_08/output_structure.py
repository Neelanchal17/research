from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for NCQ (Native Command Queuing) optimizer implementation."""
    code: str  # C code implementing ncq_init, ncq_enqueue, ncq_get_optimal_order, ncq_get_commands_reordered, ncq_get_seek_savings functions
