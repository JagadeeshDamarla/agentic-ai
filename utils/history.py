import json
import os
from datetime import datetime

HISTORY_DIR = "chat_history/"

def save_session_to_file(session_data: list):
    """Saves the current list of Q&A pairs to a timestamped JSON file."""
    
    if not session_data:
        print("⚠️  Session is empty. Nothing to save.")
        return

    # Ensure directory exists
    os.makedirs(HISTORY_DIR, exist_ok=True)
    
    # Generate timestamped filename (e.g., chat_2023-10-27_10-30-05.json)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"chat_{timestamp}.json"
    filepath = os.path.join(HISTORY_DIR, filename)
    
    try:
        with open(filepath, "w") as f:
            json.dump(session_data, f, indent=2)
        print(f"✅ Session saved to: {filepath}")
    except Exception as e:
        print(f"❌ Error saving history: {e}")