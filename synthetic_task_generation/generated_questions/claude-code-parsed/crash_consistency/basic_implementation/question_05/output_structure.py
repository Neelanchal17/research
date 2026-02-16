from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing ext4/e2fsck block bitmap consistency checker."""
    code: str  # C code implementing bitmap_checker_init, bitmap_checker_set_bitmap, bitmap_checker_mark_in_use, bitmap_checker_check functions
