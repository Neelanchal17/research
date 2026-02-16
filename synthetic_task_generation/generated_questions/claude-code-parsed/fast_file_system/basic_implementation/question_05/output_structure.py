from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext2-style block group summary information tracking."""
    code: str  # C code implementing summary_init, summary_alloc_block, summary_free_block, summary_alloc_inode, summary_free_inode, summary_find_best_cg functions
