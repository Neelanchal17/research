from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a DMA controller for memory-to-device and device-to-memory transfers."""
    code: str  # C code implementing dma_init, dma_destroy, dma_setup_transfer, dma_start_transfer, dma_is_complete, dma_get_bytes_transferred, dma_abort_transfer functions
