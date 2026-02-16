from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an interrupt vector table manager."""
    code: str  # C code implementing irq_init, irq_register_handler, irq_unregister_handler, irq_trigger, irq_get_registered_count, irq_has_handler functions
