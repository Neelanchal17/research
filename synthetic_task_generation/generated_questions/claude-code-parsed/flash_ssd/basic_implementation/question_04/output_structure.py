from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a greedy garbage collection victim selector."""
    code: str  # C code implementing gc_selector_init, gc_selector_destroy, gc_selector_select_victim, gc_selector_update_valid_count, gc_selector_increment_valid, gc_selector_decrement_valid, gc_selector_get_reclaimable_pages functions
