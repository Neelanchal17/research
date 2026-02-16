from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing kernel block layer crash injection framework for testing."""
    code: str  # C code implementing crash_injector_init, crash_injector_write, crash_injector_sync, crash_injector_set_crash_point, crash_injector_has_crashed, crash_injector_reset, crash_injector_get_persisted functions
