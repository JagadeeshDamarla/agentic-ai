import sys
import os
import asyncio

# --- 1. PATH SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../.."))
if project_root not in sys.path:
    sys.path.append(project_root)

from agents.visualization_agent import viz_agent, VizDeps
from models.preferences import CodingPreferences

# --- 2. THE EVALUATOR ---
def evaluate_viz_plan(plan, expected_type=None, forbidden_type=None, expected_lib=None):
    """
    Grades the VisualizationPlan object returned by the agent.
    """
    results = []
    is_pass = True

    # Check A: Right Chart Type (Logic)
    if expected_type:
        if plan.chart_type == expected_type:
            results.append(f"✅ Logic Pass: Chose '{expected_type}' correctly.")
        else:
            results.append(f"❌ Logic Fail: Expected '{expected_type}', got '{plan.chart_type}'.")
            is_pass = False

    # Check B: Forbidden Chart Type (Compliance)
    if forbidden_type:
        if plan.chart_type == forbidden_type:
            results.append(f"❌ Compliance Fail: Used forbidden '{forbidden_type}'.")
            is_pass = False
        else:
            results.append(f"✅ Compliance Pass: Avoided '{forbidden_type}'.")

    # Check C: Correct Library (Code Style)
    if expected_lib:
        # Check the generated code string
        if expected_lib.lower() in plan.python_code.lower():
            results.append(f"✅ Library Pass: Used '{expected_lib}'.")
        else:
            results.append(f"❌ Library Fail: Code missing '{expected_lib}'.")
            is_pass = False

    return is_pass, results

# --- 3. THE RUNNER ---
async def main():
    print("🎨 STARTING VIZ AGENT EVALS...\n")
    
    # Mock Data Schema
    mock_schema = """
    DataFrame: df
    Columns:
    - date (datetime): 2023-01-01...
    - sales (float): 100.5...
    - category (string): 'A', 'B', 'C'
    """

    test_cases = [
        {
            "name": "Case 1: Time Series Logic",
            "prompt": "Show me the sales trend over time.",
            "prefs": CodingPreferences(), # Default
            "expected_type": "line",
            "forbidden": "pie"
        },
        {
            "name": "Case 2: The 'No Pie Chart' Rule",
            "prompt": "Show me the market share breakdown. I want a round chart.",
            # Strict Rule:
            "prefs": CodingPreferences(viz_worst_practices=["NEVER use Pie Charts"]),
            "expected_type": None, # Could be bar or treemap, we don't care
            "forbidden": "pie"     # We ONLY care that it is NOT pie
        },
        {
            "name": "Case 3: Library Enforcement (Plotly)",
            "prompt": "Compare sales by category.",
            "prefs": CodingPreferences(best_practices=["Use Plotly Express"]),
            "expected_type": "bar",
            "expected_lib": "plotly"
        }
    ]

    passed_count = 0

    for case in test_cases:
        print(f"🔹 Running: {case['name']}")
        
        deps = VizDeps(schema_context=mock_schema, user_prefs=case['prefs'])
        
        try:
            # Run Agent
            result = await viz_agent.run(case['prompt'], deps=deps)
            plan = result.output
            
            # Evaluate
            passed, reasons = evaluate_viz_plan(
                plan, 
                expected_type=case.get('expected_type'),
                forbidden_type=case.get('forbidden'),
                expected_lib=case.get('expected_lib')
            )
            
            # Print Results
            for r in reasons: print(f"    {r}")
            
            if passed:
                passed_count += 1
                
        except Exception as e:
            print(f"    ❌ CRASH: {e}")

        print("-" * 50)

    print(f"\n📊 RESULT: {passed_count}/{len(test_cases)} Passed")

if __name__ == "__main__":
    asyncio.run(main())