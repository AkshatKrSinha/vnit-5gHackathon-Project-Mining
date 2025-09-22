import pandas as pd
import numpy as np
import os

# --- CONFIGURATION ---
INPUT_DIR = r"C:\Projects\Hackathon\5GBackend\Tests\3. Labelling"
OUTPUT_DIR = r"C:\Projects\Hackathon\5GBackend\Tests\4. Features" # A new folder for the final output

INPUT_FILENAME = os.path.join(INPUT_DIR, "master_dataset_labeled.csv")
OUTPUT_FILENAME = os.path.join(OUTPUT_DIR, "master_dataset_features.csv")

# List of columns to normalize and generate features for.
FEATURE_COLUMNS = [
    'accel_x', 'accel_y', 'accel_z',
    'gyro_x', 'gyro_y', 'gyro_z',
    'pitch', 'roll',
    'displacement_1', 'displacement_2',
    'weight',
    'soil_moisture_percent'
]

# Rolling window sizes in seconds.
ROLLING_WINDOWS_SECONDS = [3, 5, 10]
DATA_FREQUENCY_HZ = 10 # 10 data points per second


def normalize_per_test(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalizes sensor data based on the initial stable state of each test.
    """
    print("Normalizing data based on each test's initial stable state...")
    
    # List to hold the normalized dataframes for each group
    normalized_groups = []
    
    for test_id, group in df.groupby('test_id'):
        group = group.copy()
        
        # Find the initial stable data (first 5 seconds of label 0)
        stable_data = group[group['label'] == 0].head(5 * DATA_FREQUENCY_HZ)
        
        if stable_data.empty:
            print(f"  - ⚠️ Warning: No initial stable data found for test '{test_id}'. Skipping normalization for this test.")
            # Still create normalized columns, but fill with 0 to maintain schema
            for col in FEATURE_COLUMNS:
                group[f'{col}_normalized'] = group[col] - group[col].iloc[0] if not group.empty else 0
            normalized_groups.append(group)
            continue

        # Calculate the baseline (mean of the initial stable period)
        baselines = stable_data[FEATURE_COLUMNS].mean()
        
        # Create new '_normalized' columns by subtracting the baseline
        for col in FEATURE_COLUMNS:
            group[f'{col}_normalized'] = group[col] - baselines[col]
            
        normalized_groups.append(group)
        
    # Combine the processed groups back into a single dataframe
    return pd.concat(normalized_groups)


def create_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Generates time-series features based on the normalized columns.
    """
    # Use the newly created normalized column names for feature generation
    normalized_cols = [f'{col}_normalized' for col in FEATURE_COLUMNS]
    
    # Calculate window sizes in number of samples
    rolling_windows_samples = [sec * DATA_FREQUENCY_HZ for sec in ROLLING_WINDOWS_SECONDS]
    
    print("\nGenerating rolling averages, standard deviations, and gradients...")
    
    # Group by each test to prevent data leakage across experiments
    grouped = df.groupby('test_id')
    processed_groups = []

    for test_id, group in grouped:
        group = group.copy()
        for col in normalized_cols:
            # --- Create Rate of Change (Gradient) Features ---
            group[f'{col}_grad'] = group[col].diff()

            # --- Create Rolling Features ---
            for window, sec in zip(rolling_windows_samples, ROLLING_WINDOWS_SECONDS):
                # Rolling Mean (Average)
                group[f'{col}_roll_mean_{sec}s'] = group[col].rolling(window=window, min_periods=1).mean()
                # Rolling Standard Deviation (Volatility)
                group[f'{col}_roll_std_{sec}s'] = group[col].rolling(window=window, min_periods=1).std()
        
        processed_groups.append(group)

    # Combine the processed groups back into a single dataframe
    feature_df = pd.concat(processed_groups)
    
    # The first few rows will have NaN values from rolling calculations. We drop them.
    feature_df.dropna(inplace=True)
    
    return feature_df


# --- MAIN EXECUTION ---
if __name__ == "__main__":
    try:
        labeled_dataset = pd.read_csv(INPUT_FILENAME)
    except FileNotFoundError:
        print(f"❌ Error: Input file '{INPUT_FILENAME}' not found.")
        print("Please ensure you have run the data_labelling.py script first.")
        exit()

    # --- Step 1: Normalize the data ---
    normalized_df = normalize_per_test(labeled_dataset)

    # --- Step 2: Create features from the normalized data ---
    feature_dataset = create_features(normalized_df)
    
    print("\n✅ Feature engineering complete.")
    
    # Ensure the output directory exists
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    feature_dataset.to_csv(OUTPUT_FILENAME, index=False)
    print(f"Feature-rich dataset saved to '{OUTPUT_FILENAME}'.")
    
    print("\n--- Final Dataset Summary ---")
    feature_dataset.info()