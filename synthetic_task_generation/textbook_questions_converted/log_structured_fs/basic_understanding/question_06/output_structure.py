from pydantic import BaseModel


class Response_structure(BaseModel):
    scenario_a_total: int  # Total blocks in Scenario A
    scenario_b_total: int  # Total blocks in Scenario B
    scenario_a_dead: int  # Dead blocks in Scenario A
    scenario_b_dead: int  # Dead blocks in Scenario B
    dead_ratio: int  # Ratio of dead blocks (A / B), rounded to nearest integer
    buffering_reason: str  # Single letter: A, B, C, or D
