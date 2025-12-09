from pydantic import BaseModel, Field
from typing import List

class CodingPreferences(BaseModel):
# --- General Coding Rules (for Coder Agent) ---
    best_practices: List[str] = Field(default_factory=list)
    worst_practices: List[str] = Field(default_factory=list)
    
    # --- NEW: Visualization Specific Rules (for Viz Agent) ---
    # These are the lines you were missing!
    viz_best_practices: List[str] = Field(default_factory=list)
    viz_worst_practices: List[str] = Field(default_factory=list)