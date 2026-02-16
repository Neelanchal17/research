from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of pipelined large file transfer."""
    code: str  # C code implementing pft_init, pft_create_file, pft_read_chunk, pft_read_file, and pft_get_rpc_count functions
