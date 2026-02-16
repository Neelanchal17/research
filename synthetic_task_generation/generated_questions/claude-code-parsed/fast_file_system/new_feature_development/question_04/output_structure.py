from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext4 online defragmentation system."""
    code: str  # C code implementing ext4_analyze_block_group, ext4_defrag_file, ext4_consolidate_free_space, ext4_throttled_copy functions
