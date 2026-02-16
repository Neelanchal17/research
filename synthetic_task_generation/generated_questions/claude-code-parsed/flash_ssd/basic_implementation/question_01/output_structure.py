from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a page-level FTL with L2P mapping."""
    code: str  # C code implementing ftl_init, ftl_destroy, ftl_write, ftl_read, ftl_get_free_page_count, ftl_get_valid_page_count functions
