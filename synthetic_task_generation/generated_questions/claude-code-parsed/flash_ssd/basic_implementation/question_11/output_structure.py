from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a simple SSD garbage collector."""
    code: str  # C code implementing gc_init, gc_destroy, gc_set_page_valid, gc_set_page_invalid, gc_select_victim, gc_collect_block functions
