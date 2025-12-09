from pydantic import BaseModel, Field
from typing import Literal, Optional, List

class VisualizationPlan(BaseModel):
    title: str = Field(description="The Chart Title")
    chart_type: Literal['bar', 'line', 'scatter', 'histogram', 'heatmap', 'pie','none']
    x_axis_column: str
    y_axis_column: str
    reasoning: str = Field(description="Why is this the best chart type for this data?")
    suggested_library: Literal['matplotlib', 'seaborn', 'plotly']
    python_code: str = Field(description="The executable code to generate this plot")