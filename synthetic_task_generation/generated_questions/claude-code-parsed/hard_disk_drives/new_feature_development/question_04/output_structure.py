from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for priority-aware disk scheduler with aging implementation."""
    code: str  # C code implementing priority_init, priority_submit_io, priority_get_next_request, priority_set_aging_factor, priority_get_effective_priority, priority_get_inversion_stats functions
