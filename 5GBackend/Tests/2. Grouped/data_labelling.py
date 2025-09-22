import pandas as pd
from datetime import timedelta
import os

# --- CONFIGURATION ---
# These paths are set up according to your specified directory structure.
INPUT_DIR = r"C:\Projects\Hackathon\5GBackend\Tests\2. Grouped"
OUTPUT_DIR = r"C:\Projects\Hackathon\5GBackend\Tests\3. Labelling"

MASTER_DATASET_FILENAME = os.path.join(INPUT_DIR, "master_dataset_raw.csv")
LABELS_FILENAME = os.path.join(INPUT_DIR, "labels.csv")
OUTPUT_FILENAME = os.path.join(OUTPUT_DIR, "master_dataset_labeled.csv")


def update_labels_interactively(master_df: pd.DataFrame, labels_file: str):
    """
    Interactively prompts the user to add labels for tests not yet in the labels file.
    """
    all_test_ids = set(master_df['test_id'].unique())
    
    if os.path.exists(labels_file):
        labels_df = pd.read_csv(labels_file)
        labeled_ids = set(labels_df['test_id'].unique())
    else:
        labels_df = pd.DataFrame(columns=['test_id', 'failure_elapsed_time', 'pre_failure_window_seconds', 'failure_duration_seconds'])
        labeled_ids = set()
        
    ids_to_label = all_test_ids - labeled_ids
    
    if not ids_to_label:
        print("✅ All tests are already labeled. Nothing to do.")
        return

    print(f"\nFound {len(ids_to_label)} new test(s) to label.")
    new_labels = []
    
    for test_id in sorted(list(ids_to_label)):
        print(f"\n--- Labeling Test: '{test_id}' ---")
        
        # --- NEW: Calculate and display the total duration of the test ---
        test_df = master_df[master_df['test_id'] == test_id]
        duration = test_df['timestamp'].max() - test_df['timestamp'].min()
        total_seconds = duration.total_seconds()
        minutes = int(total_seconds // 60)
        seconds = int(total_seconds % 60)
        print(f"🕒 Total duration of this test: {minutes:02d}:{seconds:02d}")
        # --- END NEW ---
        
        elapsed_time_str = input(f"➡️ Enter elapsed time to failure (format MM:SS.ms or MM:SS): ")
        pre_failure_sec = input(f"➡️ Enter pre-failure window in seconds (default 30): ") or "30"
        failure_dur_sec = input(f"➡️ Enter failure duration in seconds (default 10): ") or "10"
        
        new_labels.append({
            'test_id': test_id,
            'failure_elapsed_time': elapsed_time_str,
            'pre_failure_window_seconds': int(pre_failure_sec),
            'failure_duration_seconds': int(failure_dur_sec)
        })

    new_labels_df = pd.DataFrame(new_labels)
    updated_labels_df = pd.concat([labels_df, new_labels_df], ignore_index=True)
    updated_labels_df.to_csv(labels_file, index=False)
    print(f"\n✅ `labels.csv` has been updated with {len(new_labels)} new entries.")


def apply_labels(master_df: pd.DataFrame, labels_df: pd.DataFrame) -> pd.DataFrame:
    """
    Applies labels (0, 1, 2) to the master dataframe using elapsed time.
    """
    def parse_elapsed_time(t):
        parts = t.split(':')
        minutes = int(parts[0])
        seconds = float(parts[1])
        return timedelta(minutes=minutes, seconds=seconds)

    labels_df['elapsed_delta'] = labels_df['failure_elapsed_time'].apply(parse_elapsed_time)
    start_times = master_df.groupby('test_id')['timestamp'].min().reset_index().rename(columns={'timestamp': 'start_time'})
    labels_df = pd.merge(labels_df, start_times, on='test_id')
    labels_df['failure_timestamp'] = labels_df['start_time'] + labels_df['elapsed_delta']

    master_df['label'] = 0

    for index, row in labels_df.iterrows():
        test_id, failure_time, pre_failure_window, failure_duration = row['test_id'], row['failure_timestamp'], row['pre_failure_window_seconds'], row['failure_duration_seconds']
        
        start_pre_failure = failure_time - timedelta(seconds=pre_failure_window)
        master_df.loc[(master_df['test_id'] == test_id) & (master_df['timestamp'] >= start_pre_failure) & (master_df['timestamp'] < failure_time), 'label'] = 1
        
        start_failure = failure_time
        end_failure = failure_time + timedelta(seconds=failure_duration)
        master_df.loc[(master_df['test_id'] == test_id) & (master_df['timestamp'] >= start_failure) & (master_df['timestamp'] < end_failure), 'label'] = 2

    return master_df

# --- MAIN EXECUTION ---
if __name__ == "__main__":
    try:
        master_dataset = pd.read_csv(MASTER_DATASET_FILENAME)
    except FileNotFoundError:
        print(f"❌ Error: Could not find '{MASTER_DATASET_FILENAME}'. Please ensure it exists in the correct directory.")
        exit()

    # Convert timestamp column to datetime objects once at the beginning for efficiency.
    master_dataset['timestamp'] = pd.to_datetime(master_dataset['timestamp'])

    update_labels_interactively(master_dataset, LABELS_FILENAME)

    try:
        labels = pd.read_csv(LABELS_FILENAME)
        if not labels.empty:
            labeled_dataset = apply_labels(master_dataset, labels)
            
            if not os.path.exists(OUTPUT_DIR):
                os.makedirs(OUTPUT_DIR)
                
            labeled_dataset.to_csv(OUTPUT_FILENAME, index=False)
            print(f"\nLabeled dataset saved to '{OUTPUT_FILENAME}'.")
            print("\n--- Label Distribution ---")
            print("0 = Stable | 1 = Pre-Failure | 2 = Failure")
            print(labeled_dataset['label'].value_counts())
        else:
            print("\nNo labels found in `labels.csv`. Skipping final processing.")
    except FileNotFoundError:
        print(f"❌ Error: '{LABELS_FILENAME}' was not found or created. Please check for issues.")