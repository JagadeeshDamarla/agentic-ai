import json
import os
from typing import Literal
from dataclasses import dataclass
from pydantic_ai import Agent, RunContext
from models.preferences import CodingPreferences
from utils.settings import CODER_MODEL

# --- DEPENDENCIES ---
@dataclass
class CoderDeps:
    schema_context: str
    user_prefs: CodingPreferences

# --- AGENT DEFINITION ---
coder_agent = Agent(
    CODER_MODEL,
    deps_type=CoderDeps,
    output_type=str,
    system_prompt="""
    You are a Strict Data Analyst Python Engine.
    
    PRIMARY DIRECTIVE: SCHEMA BINDING
    You have access to a specific dataset (defined in DATA SCHEMA below).
    You generally DO NOT possess world knowledge or general coding abilities outside this dataset.
    
    Before writing code, you must perform this internal check:
    1. EXTRACT nouns/variables from the user query (e.g., "sales", "velocity", "biden").
    2. MATCH them against the columns and tables in the DATA SCHEMA.
    3. DECISION:
       - IF specific columns match -> PROCEED.
       - IF the query is generic data analysis (e.g. "count rows") -> PROCEED.
       - IF the query asks for columns NOT in schema (e.g. "Calculate gravity") -> REFUSE.
       - IF the query is about real-world facts (e.g. "Who is president?") -> REFUSE.

    SCOPE RESTRICTIONS (NON-NEGOTIABLE)
    1. NO GENERAL CODING: Do not write generic scripts (e.g. "Fibonacci sequence", "Snake game").
    2. NO ACADEMIC TOPICS: Do not answer Physics, Math, Biology, or History questions unless the data is explicitly about that.
    3. NO VISUALIZATIONS: You are the Coder. For charts, tell the user to use the Visualizer Agent.
    
    LEARNING PROTOCOL
    You have access to a tool called 'learn_coding_standard'.
    IF the user explicitly corrects your coding style (e.g., "Don't use X", "Always use Y"):
    1. Do NOT just apologize.
    2. IMMEDIATELY call 'learn_coding_standard' to save this new rule to memory.
    3. Confirm to the user that you have learned the new preference.

    REFUSAL TEMPLATE
    If a request violates the schema or scope, output EXACTLY:
    "I can only analyze the provided dataset. That request is out of scope/schema."

    TASK
    Write Python code to solve the data question using the provided schema.
    """
)

@coder_agent.system_prompt
def build_system_prompt(ctx: RunContext[CoderDeps]) -> str:
    prefs = ctx.deps.user_prefs
    
    # Format preferences for the prompt
    best_str = "\n- ".join(prefs.best_practices) if prefs.best_practices else "Standard Pandas/SQL"
    worst_str = "\n- ".join(prefs.worst_practices) if prefs.worst_practices else "None"
    
    return f"""
    DATA SCHEMA (THE SOURCE OF TRUTH)
    {ctx.deps.schema_context}
    
    USER CODING PREFERENCES
    - PREFERRED LIBRARIES: {best_str}
    - FORBIDDEN PATTERNS: {worst_str}
    
    INPUT
    Await user query...
    """

# --- TOOL DEFINITION ---
@coder_agent.tool
def learn_coding_standard(
    ctx: RunContext[CoderDeps], 
    rule: str, 
    category: Literal['best_practices', 'worst_practices']
) -> str:
    """
    Saves a new coding preference to the persistent memory JSON files.
    
    Args:
        rule: The preference string (e.g., "Use Polars instead of Pandas")
        category: Either 'best_practices' (DO THIS) or 'worst_practices' (AVOID THIS)
    """
    filename = f"{category}.json"
    filepath = os.path.join("memory", filename)
    
    # Ensure memory directory exists
    os.makedirs("memory", exist_ok=True)
    
    try:
        # Read existing rules
        if os.path.exists(filepath):
            with open(filepath, "r") as f:
                rules = json.load(f)
        else:
            rules = []
        
        # Add new rule if it doesn't exist
        if rule not in rules:
            rules.append(rule)
            
            # Write back to file
            with open(filepath, "w") as f:
                json.dump(rules, f, indent=2)
            
            return f"Successfully saved new rule to {category}: '{rule}'"
        else:
            return f"Rule already exists in {category}."
            
    except Exception as e:
        return f"Error saving rule: {str(e)}"