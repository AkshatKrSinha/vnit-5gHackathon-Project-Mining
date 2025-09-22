import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.utils.class_weight import compute_sample_weight
import xgboost as xgb
import seaborn as sns
import matplotlib.pyplot as plt
import numpy as np

# --- Configuration ---
# The path to your final, feature-engineered dataset.
DATASET_PATH = r"C:\Projects\Hackathon\5GBackend\Tests\4. Features\master_dataset_features.csv"
# Define how many seconds before the first 'Failure' event we should consider 'Critical'.
CRITICAL_WINDOW_SECONDS = 3

# ======================================================================================
# --- STAGE 1: Data Loading & Label Engineering ---
# ======================================================================================
print("--- STAGE 1: Loading data and engineering labels ---")
try:
    df = pd.read_csv(DATASET_PATH)
    print("✅ Dataset loaded successfully.")
except FileNotFoundError:
    print(f"❌ ERROR: The file was not found at {DATASET_PATH}. Please check the path.")
    exit()

# Create a new column for our engineered labels, starting with a copy of the original ones.
df['new_label'] = df['label'].copy()

# A 'time_seconds' column is needed for the window logic. Create it if it doesn't exist.
if 'time_seconds' not in df.columns:
    df['time_seconds'] = df.index * 0.1 # Assuming 10Hz data rate, adjust if needed.

# Process each experiment (test_id) separately to engineer the 'Critical' state.
for test_id in df['test_id'].unique():
    test_df = df[df['test_id'] == test_id]
    failure_events = test_df[test_df['label'] == 2]

    if not failure_events.empty:
        # Find the anchor point: the first moment of failure.
        first_failure_time = failure_events['time_seconds'].min()
        # Calculate the start of our critical window by looking back in time.
        critical_window_start_time = first_failure_time - CRITICAL_WINDOW_SECONDS

        # Create a mask to select the rows that are in the pre-failure state and within our new critical window.
        critical_mask = (
            (df['test_id'] == test_id) & (df['label'] == 1) &
            (df['time_seconds'] >= critical_window_start_time) &
            (df['time_seconds'] < first_failure_time)
        )
        # Re-label these specific rows as '2' (Critical) in our new column.
        df.loc[critical_mask, 'new_label'] = 2

# For clarity, rename columns and filter out the original failure events.
df.rename(columns={'label': 'original_label', 'new_label': 'label'}, inplace=True)
df_processed = df[df['original_label'] != 2].copy()

print("✅ Label engineering complete. New labels: 0=Stable, 1=Warning, 2=Critical.")
print("✅ Stage 1 complete.\n")


# ======================================================================================
# --- STAGE 2: Data Splitting ---
# ======================================================================================
print("--- STAGE 2: Defining features and splitting data ---")

# --- MODIFIED: Intelligent Feature Selection ---
# Get a list of all columns from the processed dataframe.
all_cols = df_processed.columns.tolist()

# Define the keywords for the engineered features we want to KEEP for training.
feature_keywords = ['_normalized', '_roll_mean', '_roll_std', '_grad']

# Create a list of feature columns by selecting only the columns that contain any of the keywords.
feature_cols = [
    col for col in all_cols
    if any(keyword in col for keyword in feature_keywords)
]

# Define X (our features) using only this curated list of engineered feature columns.
X = df_processed[feature_cols]

print(f"✅ Selected {len(feature_cols)} engineered features for training based on keywords.")

# Define Target (y) and Groups for the split.
y = df_processed['label']
groups = df_processed['test_id']

# Configure the GroupShuffleSplit to ensure experiments are not mixed.
gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
train_idx, test_idx = next(gss.split(X, y, groups))

# Create the final training and testing sets.
X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

# Verification step to guarantee no data leakage.
train_groups = groups.iloc[train_idx].unique()
test_groups = groups.iloc[test_idx].unique()
if not np.intersect1d(train_groups, test_groups).any():
    print("✅ Verification successful: No test_ids are shared between train and test sets.")
else:
    print("❌ Verification FAILED: Common test_ids found between sets.")

print("✅ Stage 2 complete.\n")


# ======================================================================================
# --- STAGE 3: Model Training & Evaluation ---
# ======================================================================================
print("--- STAGE 3: Training XGBoost model and evaluating performance ---")

# --- ADDED: Calculate Class Weights to handle imbalance ---
# This calculates a weight for each sample in the training set.
# Samples from rare classes will get a higher weight.
print("Calculating class weights to handle data imbalance...")
sample_weights = compute_sample_weight(
    class_weight='balanced',
    y=y_train
)
print("✅ Weights calculated.")

# Initialize the XGBoost Classifier for multi-class classification.
# Removed 'use_label_encoder' as it's deprecated and causes warnings.
xgb_classifier = xgb.XGBClassifier(
    objective='multi:softmax',
    num_class=3,
    eval_metric='mlogloss'
)

# Train the model on the training data, passing the calculated sample weights.
print("Training the model with sample weights...")
xgb_classifier.fit(X_train, y_train, sample_weight=sample_weights)
print("✅ Model training complete.")

# Use the trained model to make predictions on the unseen test data.
y_pred = xgb_classifier.predict(X_test)

# --- Final Results ---
print("\n--- MODEL PERFORMANCE RESULTS ---\n")

# Display the Classification Report for precision, recall, and f1-score.
target_names = ['Stable (0)', 'Warning (1)', 'Critical (2)']
print("Classification Report:")
print(classification_report(y_test, y_pred, target_names=target_names, zero_division=0))

# Display the Confusion Matrix to see prediction details.
print("\nConfusion Matrix:")
cm = confusion_matrix(y_test, y_pred, labels=[0, 1, 2])
print(cm)

# Generate a visual plot of the Confusion Matrix.
print("\nGenerating Confusion Matrix plot...")
plt.figure(figsize=(8, 6))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=target_names, yticklabels=target_names)
plt.title('Confusion Matrix')
plt.ylabel('Actual Label')
plt.xlabel('Predicted Label')
plt.show()

print("\n✅ Stage 3 complete. Workflow finished.")

