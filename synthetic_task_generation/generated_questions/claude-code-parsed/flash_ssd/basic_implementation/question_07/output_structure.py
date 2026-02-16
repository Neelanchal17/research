from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a block-level FTL with direct mapping."""
    code: str  # C code implementing block_ftl_init, block_ftl_destroy, block_ftl_write_page, block_ftl_read_page, block_ftl_get_total_flash_writes functions
