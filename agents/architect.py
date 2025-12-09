import os
import json
import pandas as pd
from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from dataclasses import dataclass
from typing import Dict
from utils.settings import ARCHITECT_MODEL

# --- MODELS ---
class ColumnDetails(BaseModel):
    name: str = Field(description="Name of the column")
    desc: str = Field(description="Description of the column content (max 10 words)")
    data_type: str = Field(description="Inferred data type (e.g., numerical, categorical, text)")

class FileMetadata(BaseModel):
    filename: str
    overview: str = Field(description="Brief overview of the entire dataset")
    columns: Dict[str, ColumnDetails] 

# --- DEPENDENCIES ---
@dataclass
class ArchitectDeps:
    filename: str
    sample_values: str 

# --- AGENT ---
architect_agent = Agent(
    ARCHITECT_MODEL,
    deps_type=ArchitectDeps,
    output_type=FileMetadata,
    system_prompt="""
    You are an intelligent Data Architect.
    Analyze the provided dataframe sample.
    1. Provide a high-level overview.
    2. For EACH column, provide a schema definition.
    3. Keep descriptions concise.
    """
)

@architect_agent.system_prompt
def add_data_context(ctx: RunContext[ArchitectDeps]) -> str:
    return f"""
    ANALYSIS CONTEXT for file: {ctx.deps.filename}
    SAMPLE DATA:
    {ctx.deps.sample_values}
    """

# --- MAIN EXECUTION FUNCTION ---
async def generate_metadata_store(target_folder: str = "data/"):
    MEMORY_DIR = "memory/"
    
    print(F"Architect Agent is running with model {ARCHITECT_MODEL}")
    print(f"Agent started. Scanning '{target_folder}'...")
    
    # 1. Validation: Check if folder exists
    if not os.path.exists(target_folder):
        print(f"Error: The directory '{target_folder}' does not exist.")
        return # STOP

    # 2. Get list of CSVs
    all_files = os.listdir(target_folder)
    csv_files = [f for f in all_files if f.endswith(".csv")]

    # 3. Validation: Check if CSVs exist
    if not csv_files:
        print(f"⚠️  STOPPING: No CSV files found in '{target_folder}'.")
        print("   Please add .csv files to the folder and try again.")
        return # STOP

    print(f"   Found {len(csv_files)} CSV files. Processing...")

    # Ensure memory dir exists
    os.makedirs(MEMORY_DIR, exist_ok=True)

    # 4. Process each file individually
    for filename in csv_files:
        filepath = os.path.join(target_folder, filename)
        
        # Create a unique metadata filename: "UberDataset.csv" -> "UberDataset-metadata.json"
        clean_name = os.path.splitext(filename)[0]
        meta_filename = f"{clean_name}-metadata.json"
        meta_path = os.path.join(MEMORY_DIR, meta_filename)

        try:
            print(f"   Reading {filename}...")
            df = pd.read_csv(filepath)
            
            current_deps = ArchitectDeps(
                filename=filename,
                sample_values=df.head(5).to_string(index=False)
            )

            result = await architect_agent.run(
                "Generate metadata for this dataset.", 
                deps=current_deps
            )
            
            # 5. Save INDIVIDUAL file
            with open(meta_path, "w") as f:
                # We save it as a list to match previous structure expectations if needed, 
                # or just the object. Let's wrap it in "files" to keep the schema consistent.
                # But since it's individual, direct dump is cleaner.
                json.dump(result.output.model_dump(), f, indent=2)
            
            print(f"Saved metadata to {meta_path}")

        except Exception as e:
            print(f"Failed to process {filename}: {e}")

    print("Architect Run Complete.")