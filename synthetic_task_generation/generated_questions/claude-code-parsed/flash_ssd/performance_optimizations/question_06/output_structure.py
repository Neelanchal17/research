from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of background garbage collection with adaptive intensity."""
    code: str  # C code implementing bgc_init, bgc_destroy, bgc_set_io_load, bgc_should_run, bgc_get_intensity functions
