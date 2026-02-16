from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for disk queue visualization and heatmap implementation."""
    code: str  # C code implementing viz_init, viz_update_head_position, viz_add_pending_request, viz_remove_pending_request, viz_render_text, viz_render_heatmap, viz_get_queue_depth_history functions
