import os
import glob
import pandas as pd

# --- CONFIGURATION ---
# The script will look for any file starting with this prefix in the current directory.
# This matches the output of your data_queryprocessing.py script.
FILE_PATTERN = "processed_data_*.csv"
OUTPUT_FILENAME = "C:/Projects/Hackathon/5GBackend/Tests/2. Grouped/master_dataset_raw.csv"

def consolidate_datasets(path: str, pattern: str) -> pd.DataFrame | None:
    """
    Finds all CSV files matching a pattern in a directory, loads them,
    and consolidates them into a single pandas DataFrame.
    """
    # Create the full search path
    search_path = os.path.join(path, pattern)
    
    # Use glob to find all files that match the pattern
    all_files = glob.glob(search_path)
    
    if not all_files:
        print(f"❌ Error: No files found matching the pattern '{pattern}' in the directory.")
        print("Please ensure this script is in the same folder as your data files.")
        return None
        
    print(f"Found {len(all_files)} data files to consolidate:")
    for f in all_files:
        print(f"  - {os.path.basename(f)}")
        
    # Create a list to hold the individual dataframes
    df_list = []
    for filename in all_files:
        df = pd.read_csv(filename)
        df_list.append(df)
        
    # Concatenate all dataframes in the list into a single master dataframe
    print("\nConsolidating files...")
    master_df = pd.concat(df_list, ignore_index=True)
    
    return master_df

# --- MAIN EXECUTION ---
if __name__ == "__main__":
    # Get the directory where the script is located
    current_directory = os.path.dirname(os.path.realpath(__file__))
    
    master_dataset = consolidate_datasets(path=current_directory, pattern=FILE_PATTERN)
    
    if master_dataset is not None:
        print(f"\n✅ Consolidation complete. The master dataset has {len(master_dataset)} total rows.")
        
        # Save the consolidated dataframe to a new CSV file
        output_path = os.path.join(current_directory, OUTPUT_FILENAME)
        master_dataset.to_csv(output_path, index=False)
        
        print(f"Master dataset saved to '{OUTPUT_FILENAME}'.")
        print("\n--- Data Preview ---")
        print(master_dataset.head())