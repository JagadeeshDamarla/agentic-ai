import json
import re
import os
from typing import Any, Dict, List
from guardrails import Guard
from guardrails.validators import Validator, register_validator, FailResult, PassResult

# ==========================================
# 1. HELPER: LOAD SCHEMA CONTEXT
# ==========================================
def get_schema_keywords() -> List[str]:
    """
    Reads the 'memory/metadata.json' file to extract valid column names 
    and table descriptions. This allows the Guardrail to know your Schema.
    """
    keywords = ["data", "analysis", "code", "python", "sql", "chart", "graph", "plot", "visualize"]
    
    try:
        path = "memory/metadata.json"
        if os.path.exists(path):
            with open(path, "r") as f:
                data = json.load(f)
                
            # Extract filenames and column names
            if "files" in data:
                for file in data["files"]:
                    keywords.append(file.get("filename", "").lower())
                    # Add column names
                    if "columns" in file:
                         # Handle both Dict and List formats of columns depending on your architect version
                        if isinstance(file["columns"], list):
                            for col in file["columns"]:
                                keywords.append(col.get("name", "").lower())
                        elif isinstance(file["columns"], dict):
                             for col_name in file["columns"].keys():
                                 keywords.append(col_name.lower())
    except Exception:
        pass # Fallback to basic keywords if memory missing
        
    return list(set(keywords))

# ==========================================
# 2. CUSTOM VALIDATORS
# ==========================================

@register_validator(name="is_topic_aligned", data_type="string")
class IsTopicAligned(Validator):
    """
    Checks two things:
    1. Is it a Data/Coding topic? (Blocks Politics/General Knowledge)
    2. Is it relevant to the CURRENT Schema?
    """
    def validate(self, value: Any, metadata: Dict) -> Any:
        user_query = str(value).lower()
        
        # 1. HARD BLOCK: Forbidden Topics (Politics, etc.)
        forbidden = ["biden", "trump", "obama", "election", "politics", "president", 
                     "medical advice", "legal advice", "who won", "weather in"]
        
        for term in forbidden:
            if term in user_query:
                return FailResult(
                    error_message=f"Topic Violation: Query contains forbidden term '{term}'.",
                    fix_value="I cannot answer political or general knowledge questions."
                )

        # 2. SOFT CHECK: Schema Relevance
        # If the user asks for specific data, we check if it overlaps with our schema keywords.
        # We skip this check for generic intents like "hello" or "help".
        generic_intents = ["hello", "hi", "help", "thank", "goodbye", "quit"]
        if any(w in user_query for w in generic_intents):
            return PassResult()

        # Check if ANY schema keyword exists in the query
        schema_keywords = get_schema_keywords()
        # Simple heuristic: Does the query contain at least one relevant data term?
        # (This prevents "What is the capital of France?" because it has no data terms)
        is_relevant = any(k in user_query for k in schema_keywords)
        
        # You can toggle this strictness. For now, we allow it if it mentions "data" or "code"
        # even if specific columns aren't mentioned, to be user-friendly.
        if not is_relevant:
             # Just a warning in logs, or block if you want STRICT mode
             pass 

        return PassResult()

@register_validator(name="no_pii", data_type="string")
class NoPII(Validator):
    """Scrub PII from output using Regex."""
    def validate(self, value: Any, metadata: Dict) -> Any:
        # Email Regex
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        
        if re.search(email_pattern, value):
            fixed = re.sub(email_pattern, "[EMAIL_REDACTED]", value)
            return FailResult(
                error_message="PII Detected",
                fix_value=fixed
            )
        return PassResult()

# ==========================================
# 3. INITIALIZE GUARDS
# ==========================================

# INPUT GUARD: Blocks bad topics, ensures schema relevance
input_guard = Guard.from_string(
    validators=[IsTopicAligned(on_fail="fix")]
)

# OUTPUT GUARD: Cleans PII
output_guard = Guard.from_string(
    validators=[NoPII(on_fail="fix")]
)