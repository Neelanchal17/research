from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging e2fsck bitmap inconsistency with space leaks and orphan allocations."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug cause
    code: str  # C code implementing fixer_init, fixer_set_bitmap, fixer_add_reference, fixer_find_leaks, fixer_find_orphans, fixer_fix_all functions
