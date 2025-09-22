import os
import pandas as pd
from influxdb_client import InfluxDBClient
from dotenv import load_dotenv
import warnings

# Suppress pandas future warning from the influxdb-client library
warnings.simplefilter(action='ignore', category=FutureWarning)

# Load credentials from .env file
load_dotenv()
INFLUX_URL = os.getenv("INFLUX_URL")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN")
INFLUX_ORG = os.getenv("INFLUX_ORG")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET")

# The measurement name matches the backend script
MEASUREMENT_NAME = "slope_test"

def get_all_test_ids(client: InfluxDBClient) -> list:
    """Queries InfluxDB to get a list of all unique test_id tags."""
    print("Finding all available Test IDs in the database...")
    query = f'''
    import "influxdata/influxdb/schema"

    schema.tagValues(
        bucket: "{INFLUX_BUCKET}",
        tag: "test_id",
        predicate: (r) => r._measurement == "{MEASUREMENT_NAME}",
        start: -30d
    )
    '''
    try:
        query_api = client.query_api()
        result = query_api.query(query=query)
        test_ids = [row.values['_value'] for table in result for row in table.records]
        return sorted(list(set(test_ids))) # Return sorted unique IDs
    except Exception as e:
        print(f"❌ An error occurred while fetching Test IDs: {e}")
        return []

def query_and_pivot_data(test_id: str, client: InfluxDBClient) -> pd.DataFrame | None:
    """
    Queries raw data for a specific test_id, gets ALL points, and pivots it.
    """
    print(f"\nQuerying all raw data for test_id='{test_id}'...")
    query = f'''
    from(bucket: "{INFLUX_BUCKET}")
      |> range(start: -30d) 
      |> filter(fn: (r) => r["_measurement"] == "{MEASUREMENT_NAME}")
      |> filter(fn: (r) => r["test_id"] == "{test_id}")
      |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
      |> drop(columns: ["_start", "_stop", "device_id", "test_id", "_measurement", "result", "table"])
    '''
    
    query_api = client.query_api()
    df = None
    
    try:
        df = query_api.query_data_frame(query=query)
    except Exception as e:
        print(f"❌ An error occurred while querying for '{test_id}': {e}")
        return None

    if df is None or df.empty:
        print(f"⚠️ Warning: No data found for test_id='{test_id}'.")
        return None
        
    df.rename(columns={'_time': 'timestamp'}, inplace=True)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['test_id'] = test_id
    df.set_index('timestamp', inplace=True)
    
    print(f"✅ Successfully loaded and pivoted {len(df)} data points.")
    return df

def save_dataframe(df: pd.DataFrame, test_id: str):
    """Saves the dataframe to a CSV file."""
    output_filename = f"processed_data_{test_id}.csv"
    df.to_csv(output_filename)
    print(f"✅ Data for '{test_id}' saved to '{output_filename}'.")


# --- MAIN EXECUTION ---
if __name__ == "__main__":
    if not all([INFLUX_URL, INFLUX_TOKEN, INFLUX_ORG, INFLUX_BUCKET]):
        print("❌ Critical Error: Missing environment variables in .env file.")
        exit()

    influx_client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
    
    try:
        print("\n--- OmniRod Data Exporter ---")
        print("1. Query a single Test ID")
        print("2. Query all available Test IDs")
        choice = input("➡️ Please enter your choice (1 or 2): ")

        if choice == '1':
            target_test_id = input("➡️ Please enter the Test ID to query: ")
            if not target_test_id:
                print("❌ Error: Test ID cannot be empty.")
            else:
                ml_ready_df = query_and_pivot_data(test_id=target_test_id, client=influx_client)
                if ml_ready_df is not None:
                    save_dataframe(ml_ready_df, target_test_id)

        elif choice == '2':
            all_ids = get_all_test_ids(client=influx_client)
            if not all_ids:
                print("❌ No Test IDs found in the database.")
            else:
                print(f"Found {len(all_ids)} tests to process: {', '.join(all_ids)}")
                for test_id in all_ids:
                    ml_ready_df = query_and_pivot_data(test_id=test_id, client=influx_client)
                    if ml_ready_df is not None:
                        save_dataframe(ml_ready_df, test_id)
                print("\n✅ All available tests have been processed.")
        
        else:
            print("❌ Invalid choice. Please run the script again and enter 1 or 2.")

    except KeyboardInterrupt:
        print("\n\n👋 Execution stopped by user. Exiting.")
    finally:
        influx_client.close()
        print("\nInfluxDB client connection closed.")