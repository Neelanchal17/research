from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an interrupt controller for managing device interrupts."""
    code: str  # C code implementing ic_init, ic_register_handler, ic_unregister_handler, ic_handle_interrupt, ic_enable_irq, ic_disable_irq functions
