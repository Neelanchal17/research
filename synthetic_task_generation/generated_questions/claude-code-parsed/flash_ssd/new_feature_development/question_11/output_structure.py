from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of atomic write support for multi-page transactions."""
    code: str  # C code implementing aws_init, aws_destroy, aws_begin_txn, aws_add_page, aws_commit, aws_abort, aws_read functions
