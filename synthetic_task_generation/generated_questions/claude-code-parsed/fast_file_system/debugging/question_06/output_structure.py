from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging extent tree management bug with missing extent merging."""
    answer: str  # MCQ answer letter (A, B, C, or D) identifying the root cause
    code: str  # Corrected C code for extent_tree_lookup, extent_tree_insert, extent_tree_remove functions
