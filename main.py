import asyncio
import os
import json
from datetime import datetime
from dotenv import load_dotenv
import logfire
from colorama import Fore, Style, init

# --- IMPORTS ---
from agents.architect import generate_metadata_store
from agents.coder_agent import coder_agent, CoderDeps
from agents.visualization_agent import viz_agent, VizDeps
from models.preferences import CodingPreferences
from utils.history import save_session_to_file

# --- IMPORT GUARDRAILS ---
from agents.guard_agent import input_guard, output_guard

# 1. SETUP
load_dotenv()
init(autoreset=True)

# opik setup
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = "http://localhost:5173/api/v1/private/otel"
os.environ["OTEL_METRICS_EXPORTER"] = "none"
_ = logfire.configure(send_to_logfire=False)
logfire.instrument_httpx(capture_all=True)


# --- HELPERS ---
def load_metadata_context():
    """
    Scans memory/ folder for ALL files ending in '-metadata.json' 
    and combines them into one context string.
    """
    memory_dir = "memory/"
    if not os.path.exists(memory_dir):
        return None

    combined_context = ""
    found_any = False
    
    for filename in os.listdir(memory_dir):
        if filename.endswith("-metadata.json"):
            found_any = True
            path = os.path.join(memory_dir, filename)
            try:
                with open(path, "r") as f:
                    data = json.load(f)
                    # Pretty print the JSON string to append it
                    combined_context += f"\n--- TABLE: {filename} ---\n"
                    combined_context += json.dumps(data, indent=2)
            except Exception:
                pass
    
    if not found_any:
        return None
        
    return combined_context

def check_memory_exists():
    """Returns True if at least one metadata file exists."""
    if not os.path.exists("memory/"): return False
    # Check for ANY file ending in -metadata.json
    for f in os.listdir("memory/"):
        if f.endswith("-metadata.json"):
            return True
    return False


def load_user_preferences() -> CodingPreferences:
    def load_json(filename):
        try:
            with open(f"memory/{filename}", "r") as f: return json.load(f)
        except: return []
    return CodingPreferences(
        best_practices=load_json("best_practices.json"),
        worst_practices=load_json("worst_practices.json"),
        viz_best_practices=load_json("viz_best_practices.json"),
        viz_worst_practices=load_json("viz_worst_practices.json")
    )

def print_header(title):
    print(f"\n{Fore.CYAN}{'='*50}")
    print(f"   🤖 SECOND BRAIN: {title.upper()}")
    print(f"{'='*50}{Style.RESET_ALL}")

# --- MAIN LOOP ---
async def main_menu():
    print_header("System Online")
    session_history = []
    
    while True:
        print(f"\n{Fore.YELLOW}Select an Agent:{Style.RESET_ALL}")
        print("1. 🏗️  The Architect   (Scan CSVs & Build Memory)")
        print("2. 💻 The Coder       (Generate Python/SQL code)")
        print("3. 🎨 The Visualizer  (Plan Charts & Graphs)")
        print("q. Quit")
        
        choice = input(f"\n> ")

        # =====================================================
        # 🔒 GLOBAL INPUT GUARDRAIL (Applies to Options 2 & 3)
        # =====================================================
        if choice in ['2', '3']:
            user_query = input("Enter your request: ")
            
            print(f"{Fore.YELLOW}🛡️  Guardrails AI: Checking topic & schema alignment...{Style.RESET_ALL}")
            
            # 1. Validate Input
            validation = input_guard.validate(user_query)
            
            if validation.validation_passed is False:
                # The validator failed (e.g. Political topic found)
                # We show the 'fix_value' which is our refusal message
                print(f"{Fore.RED}🚫 BLOCKED: {validation.validated_output}{Style.RESET_ALL}")
                continue # Skip agent execution
            
            # If valid, proceed with the query
            safe_query = user_query 

        # --- OPTION 1: ARCHITECT ---
        if choice == '1':
            print_header("Architect Agent")
            
            # 1. Define Default
            default_folder = "data/"
            
            # 2. Ask User for Confirmation
            print(f"I am about to scan the default folder: {Fore.YELLOW}'{default_folder}'{Style.RESET_ALL}")
            confirm = input(f"Proceed with this folder? (y/n) [Default: y]: ").strip().lower()

            target_folder = default_folder
            
            # 3. Handle Custom Folder Input
            if confirm == 'n':
                custom_path = input("Enter the full path to your data folder: ").strip()
                # Sanitize input (remove quotes if user dragged & dropped the folder)
                target_folder = custom_path.replace("'", "").replace('"', "")
            
            # 4. Run the Agent with the chosen folder
            print(f"\n{Fore.GREEN}🚀 Launching Architect on: {target_folder}{Style.RESET_ALL}")
            
            # Note: We pass the target_folder to the function we updated in the previous step
            await generate_metadata_store(target_folder)
            
            # 5. Unlock the menu message
            if check_memory_exists():
                print(f"\n{Fore.GREEN}✅ Memory Built! Options 2 and 3 are now UNLOCKED.{Style.RESET_ALL}")
            
            continue

        # --- OPTION 2: CODER ---
        elif choice == '2':
            print_header("Coder Agent")
            schema = load_metadata_context()
            if not schema:
                print(f"{Fore.RED} No memory found. Run Option 1 first!{Style.RESET_ALL}")
                continue

            prefs = load_user_preferences()
            deps = CoderDeps(schema_context=schema, user_prefs=prefs)
            
            print(f"{Fore.GREEN}Thinking...{Style.RESET_ALL}")
            try:
                result = await coder_agent.run(safe_query, deps=deps)
                raw_output = result.output if hasattr(result, 'output') else str(result)
                
                # 🔒 OUTPUT GUARDRAIL (PII Check)
                out_valid = output_guard.validate(raw_output)
                safe_output = out_valid.validated_output

                print(f"\n{Fore.BLUE}--- GENERATED CODE ---{Style.RESET_ALL}")
                print(safe_output)
                print(f"{Fore.BLUE}----------------------{Style.RESET_ALL}")
                
                session_history.append({"agent": "Coder", "query": safe_query, "response": safe_output})

            except Exception as e:
                print(f"{Fore.RED}Error: {e}{Style.RESET_ALL}")

        # --- OPTION 3: VISUALIZER ---
        elif choice == '3':
            print_header("Visualization Agent")
            schema = load_metadata_context()
            if not schema:
                print(f"{Fore.RED}❌ No memory found. Run Option 1 first!{Style.RESET_ALL}")
                continue

            prefs = load_user_preferences()
            deps = VizDeps(schema_context=schema, user_prefs=prefs)
            
            print(f"{Fore.GREEN}Designing plan...{Style.RESET_ALL}")
            try:
                result = await viz_agent.run(safe_query, deps=deps)
                plan = result.output
                
                # 🔒 OUTPUT GUARDRAIL (Sanitize Code in Plan)
                code_valid = output_guard.validate(plan.python_code)
                safe_code = code_valid.validated_output
                
                print(f"\n{Fore.MAGENTA}=== VIZ STRATEGY ==={Style.RESET_ALL}")
                print(f"📊 Type: {plan.chart_type}")
                print(f"🧠 Logic: {plan.reasoning}")
                print(f"\n{Fore.CYAN}--- PYTHON CODE ---{Style.RESET_ALL}")
                print(safe_code)
                print(f"{Fore.CYAN}-------------------{Style.RESET_ALL}")
                
                session_history.append({"agent": "Visualizer", "query": safe_query, "response": safe_code})
                
            except Exception as e:
                print(f"{Fore.RED}Error: {e}{Style.RESET_ALL}")

        # --- QUIT ---
        elif choice.lower() in ['q', 'quit']:
            if session_history:
                if input("\n💾 Save session history? (y/n): ").lower() == 'y':
                    save_session_to_file(session_history)
            print("Shutting down.")
            break

if __name__ == "__main__":
    os.makedirs("memory", exist_ok=True)
    asyncio.run(main_menu())