from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of file change notification functions."""
    code: str  # C code implementing notify_init, notify_add_watch, notify_remove_watch, notify_emit, notify_poll, notify_pending functions
