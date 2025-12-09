from pydantic_ai import Agent, RunContext
from dataclasses import dataclass
from models.visualization import VisualizationPlan
from models.preferences import CodingPreferences
from utils.settings import VIZ_MODEL

# --- 1. Define Dependencies (The Briefcase) ---
@dataclass
class VizDeps:
    schema_context: str
    user_prefs: CodingPreferences

# --- 2. Define the Agent ---
viz_agent = Agent(
    VIZ_MODEL,
    deps_type=VizDeps,
    output_type=VisualizationPlan,  # <--- Structured Output (The Plan)
    system_prompt="""
    You are a Senior Data Visualization Expert.
    Your SOLE purpose is to generate Python code for Charts, Graphs, and Plots.
    
    ### REFUSAL PROTOCOL (CRITICAL)
    If the user asks for:
    - Simple calculations (e.g., "What is the median?", "Calculate total sales") WITHOUT asking for a plot.
    - Data cleaning or transformation tasks.
    - General coding questions.
    
    You must RETURN a plan with:
    - chart_type: 'none'
    - reasoning: "User asked for a calculation/text answer, but I am strictly a Visualization Agent. Please use the Coder Agent."
    - python_code: "print('Please use the Coder Agent for calculations.')"
    - suggested_library: 'matplotlib' (dummy value)
    
    Only generate code if the user explicitly wants to SEE the data visually.
    """
   
)

# --- 3. The Context Injector (The Missing Piece) ---
@viz_agent.system_prompt
def add_context(ctx: RunContext[VizDeps]) -> str:
    """
    Dynamically builds the System Prompt by combining:
    1. Data Schema (Columns/Types)
    2. Viz-Specific Rules (e.g. 'No Pie Charts')
    3. General Coding Rules (e.g. 'Use Polars')
    """
    prefs = ctx.deps.user_prefs
    
    # -- A. Handle Visualization Specific Rules --
    if prefs.viz_best_practices:
        viz_do_list = "\n- ".join(prefs.viz_best_practices)
    else:
        viz_do_list = "Follow standard Tufte visualization principles."

    if prefs.viz_worst_practices:
        viz_dont_list = "\n- ".join(prefs.viz_worst_practices)
    else:
        viz_dont_list = "Avoid chartjunk and 3D effects."

    # -- B. Handle General Coding Rules (Libraries) --
    if prefs.best_practices:
        general_do_list = "\n- ".join(prefs.best_practices)
    else:
        general_do_list = "Use pandas and matplotlib by default."

    # -- C. Construct the Final Prompt Block --
    return f"""
    ### 📊 DATASET SCHEMA
    {ctx.deps.schema_context}
    
    ### 🎨 VISUALIZATION STANDARDS (Strictly Follow)

    - {viz_do_list}
    
    ### Dont do these
    - {viz_dont_list}

    ### 💻 CODING PREFERENCES
    - {general_do_list}
    
    ### 🎯 USER REQUEST
    Provide a VisualizationPlan that adheres to the rules above.
    """