import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# --- CONFIGURATION ---
# The script will look for the data files in the same directory it is located in.
DATA_DIR = os.path.dirname(os.path.realpath(__file__))

def visualize_test_data(df: pd.DataFrame, test_id: str):
    """
    Creates and displays a dashboard of graphs for all raw sensor values.
    """
    print("Generating plots...")
    # Set up a figure with a 3x2 grid of subplots
    fig, axes = plt.subplots(nrows=3, ncols=2, figsize=(20, 14))
    fig.suptitle(f'Sensor Data Visualization for Test ID: {test_id}', fontsize=22, weight='bold')

    # --- Plotting each sensor group ---

    # 1. Accelerometer
    axes[0, 0].plot(df.index, df['accel_x'], label='X-axis')
    axes[0, 0].plot(df.index, df['accel_y'], label='Y-axis')
    axes[0, 0].plot(df.index, df['accel_z'], label='Z-axis')
    axes[0, 0].set_title('Accelerometer Readings', fontsize=16)
    axes[0, 0].set_ylabel('Acceleration (g)')
    axes[0, 0].legend()

    # 2. Gyroscope
    axes[0, 1].plot(df.index, df['gyro_x'], label='X-axis')
    axes[0, 1].plot(df.index, df['gyro_y'], label='Y-axis')
    axes[0, 1].plot(df.index, df['gyro_z'], label='Z-axis')
    axes[0, 1].set_title('Gyroscope Readings', fontsize=16)
    axes[0, 1].set_ylabel('Angular Velocity (deg/s)')
    axes[0, 1].legend()

    # 3. Inclinometer (Pitch and Roll)
    axes[1, 0].plot(df.index, df['pitch'], label='Pitch')
    axes[1, 0].plot(df.index, df['roll'], label='Roll')
    axes[1, 0].set_title('Inclinometer Readings', fontsize=16)
    axes[1, 0].set_ylabel('Angle (degrees)')
    axes[1, 0].legend()

    # 4. Displacement Sensors
    axes[1, 1].plot(df.index, df['displacement_1'], label='Slider 1')
    axes[1, 1].plot(df.index, df['displacement_2'], label='Slider 2')
    axes[1, 1].set_title('Displacement Sensor Readings', fontsize=16)
    axes[1, 1].set_ylabel('Displacement (mm)')
    axes[1, 1].legend()

    # 5. Load Cell (Weight)
    axes[2, 0].plot(df.index, df['weight'], label='Weight', color='purple')
    axes[2, 0].set_title('Load Cell Readings', fontsize=16)
    axes[2, 0].set_ylabel('Weight (g)')
    axes[2, 0].legend()

    # 6. Soil Moisture
    axes[2, 1].plot(df.index, df['soil_moisture_percent'], label='Moisture', color='brown')
    axes[2, 1].set_title('Soil Moisture Sensor', fontsize=16)
    axes[2, 1].set_ylabel('Moisture (%)')
    axes[2, 1].legend()

    # --- Final Formatting ---
    for ax in axes.flat:
        ax.grid(True, which='both', linestyle='--', linewidth=0.5)
        ax.set_xlabel('Timestamp')
        # Rotate x-axis labels for better readability
        for label in ax.get_xticklabels():
            label.set_rotation(30)
            label.set_ha('right')

    plt.tight_layout(rect=[0, 0, 1, 0.96]) # Adjust layout to make room for the main title
    plt.show()


# --- MAIN EXECUTION ---
if __name__ == "__main__":
    # Use seaborn for a more professional plot style
    sns.set_theme(style="whitegrid", palette="deep")

    target_test_id = input("➡️ Please enter the Test ID to visualize: ")
    if not target_test_id:
        print("❌ Error: Test ID cannot be empty. Exiting.")
        exit()

    filename = f"processed_data_{target_test_id}.csv"
    filepath = os.path.join(DATA_DIR, filename)

    try:
        print(f"Loading data from '{filepath}'...")
        # We load the data and immediately set the 'timestamp' column as the index for plotting
        test_df = pd.read_csv(filepath, index_col='timestamp', parse_dates=True)
        print("✅ Data loaded successfully.")

        visualize_test_data(test_df, target_test_id)

    except FileNotFoundError:
        print(f"❌ Error: Could not find the data file '{filename}'.")
        print(f"Please ensure you have run 'data_queryprocessing.py' for this Test ID and that '{filename}' exists in the script's directory.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")