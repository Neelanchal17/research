from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging e2fsck directory entry corruption with wrong parent pointer."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug cause
    code: str  # C code implementing dir_checker_init, dir_checker_add_entry, dir_checker_set_inode_state, dir_checker_check, dir_checker_fix functions
