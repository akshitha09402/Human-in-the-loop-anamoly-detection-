import pandas as pd
import time
from datetime import datetime
import colorama
from colorama import Fore, Back, Style
import numpy as np

def load_test_dataset():
    """Load the combined test dataset"""
    print("Loading combined test dataset...")
    return pd.read_csv('combined_test_dataset.csv')

def display_prediction(index, row):
    """Display a single prediction with colored output"""
    # Initialize colorama for Windows support
    colorama.init()
    
    # Current timestamp
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Determine colors based on prediction
    anomaly_color = Fore.RED if row['is_anomaly'] == 1 else Fore.GREEN
    service_color = Fore.YELLOW
    
    # Create status strings
    anomaly_status = "ANOMALY DETECTED" if row['is_anomaly'] == 1 else "NORMAL TRAFFIC"
    data_source = row['data_source']
    service_type = row['service_type']
    protocol = row['protocol']
    
    # Calculate risk scores
    traffic_score = row['traffic_metrics_score']
    resource_score = row['resource_usage_score']
    connection_score = row['connection_state_score']
    
    # Calculate overall risk score (weighted average)
    overall_risk = (abs(traffic_score) + abs(resource_score) + abs(connection_score)) / 3
    risk_level = "HIGH" if overall_risk > 1.0 else "MEDIUM" if overall_risk > 0.5 else "LOW"
    risk_color = Fore.RED if risk_level == "HIGH" else Fore.YELLOW if risk_level == "MEDIUM" else Fore.GREEN
    
    # Print the prediction with formatting
    print("\n" + "="*80)
    print(f"{Fore.CYAN}[{current_time}] Prediction #{index + 1}{Style.RESET_ALL}")
    print(f"Status: {anomaly_color}{anomaly_status}{Style.RESET_ALL}")
    print(f"Source: {Fore.BLUE}{data_source}{Style.RESET_ALL}")
    print(f"Service: {service_color}{service_type} ({protocol}){Style.RESET_ALL}")
    print(f"Risk Level: {risk_color}{risk_level}{Style.RESET_ALL} (Score: {overall_risk:.3f})")
    print("\nRisk Scores:")
    print(f"├─ Traffic: {abs(traffic_score):.3f}")
    print(f"├─ Resource Usage: {abs(resource_score):.3f}")
    print(f"└─ Connection State: {abs(connection_score):.3f}")
    print("="*80)

def simulate_realtime_predictions():
    """Simulate real-time predictions from the test dataset"""
    # Load the dataset
    df = load_test_dataset()
    total_records = len(df)
    
    # Create a random permutation of indices
    indices = np.random.permutation(total_records)
    
    print(f"\nStarting real-time prediction simulation...")
    print(f"Total records available: {total_records}")
    print(f"Update frequency: Every 3 seconds")
    print(f"Data sources: ML_MATT and UNSW-NB15 (randomly selected)")
    print("\nPress Ctrl+C to stop the simulation...")
    time.sleep(2)  # Give time to read the intro
    
    try:
        for i, idx in enumerate(indices):
            row = df.iloc[idx]
            display_prediction(i, row)
            time.sleep(3)  # Wait for 3 seconds before next prediction
            
    except KeyboardInterrupt:
        print(f"\n\n{Fore.YELLOW}Simulation stopped by user{Style.RESET_ALL}")
        print(f"Processed {i + 1} out of {total_records} records")

if __name__ == "__main__":
    simulate_realtime_predictions() 