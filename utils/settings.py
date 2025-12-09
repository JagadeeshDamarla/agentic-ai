# settings.py
import json
import os

CONFIG_PATH = "config.json"

def get_model_config():
    print("Reading the config file...")
    if not os.path.exists(CONFIG_PATH):
        # Fallback if file is missing
        return {"default_model": "openai:gpt-4o"}
    
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)

config = get_model_config()

# Expose variables
CODER_MODEL = config.get("coder_agent_model", "anthropic:claude-sonnet-4-5")
ARCHITECT_MODEL = config.get("architect_model", "anthropic:claude-sonnet-4-5")
VIZ_MODEL = config.get("viz_agent_model", "anthropic:claude-sonnet-4-5")
