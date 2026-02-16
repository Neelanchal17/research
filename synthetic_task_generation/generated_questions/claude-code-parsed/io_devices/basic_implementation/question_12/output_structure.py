from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a scatter-gather DMA descriptor list."""
    code: str  # C code implementing sg_init, sg_destroy, sg_add_entry, sg_get_entries, sg_get_total_length, sg_get_entry_count, sg_clear, sg_merge_adjacent functions
