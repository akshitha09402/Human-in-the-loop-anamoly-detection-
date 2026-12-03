import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder, StandardScaler
import csv
from collections import defaultdict
import os
import joblib

def read_csv_with_encoding(file_path, chunk_size=1000):
    """Read CSV file with different encodings and chunk processing"""
    encodings = ['utf-8', 'latin1', 'iso-8859-1', 'cp1252']
    
    for encoding in encodings:
        try:
            print(f"Trying to read {file_path} with {encoding} encoding...")
            df = pd.read_csv(file_path, encoding=encoding)
            print(f"Successfully read {len(df)} rows with {encoding} encoding")
            return df
        except UnicodeDecodeError:
            print(f"Failed to read with {encoding} encoding")
            continue
        except Exception as e:
            print(f"Error reading file {file_path}: {str(e)}")
            raise
    
    raise ValueError(f"Could not read {file_path} with any of the attempted encodings")

def convert_to_numeric(df, columns):
    """Convert columns to numeric, handling errors"""
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce')
    return df

def preprocess_mlmatt(data):
    """Preprocess ML_MATT dataset"""
    print("\nPreprocessing ML_MATT dataset...")
    
    # Convert numeric columns
    numeric_columns = ['PRBUsageUL', 'PRBUsageDL', 'meanThr_DL', 'meanThr_UL', 
                      'maxThr_DL', 'maxThr_UL', 'meanUE_DL', 'meanUE_UL', 
                      'maxUE_DL', 'maxUE_UL', 'maxUE_UL+DL']
    
    data = convert_to_numeric(data, numeric_columns)
    
    # Create derived features
    data['total_PRB_usage'] = data['PRBUsageUL'] + data['PRBUsageDL']
    data['UL_DL_ratio'] = np.where(data['PRBUsageDL'] == 0, 0, data['PRBUsageUL'] / data['PRBUsageDL'])
    data['throughput_ratio'] = np.where(data['meanThr_DL'] == 0, 0, data['meanThr_UL'] / data['meanThr_DL'])
    
    # Encode CellName
    le = LabelEncoder()
    data['CellName_encoded'] = le.fit_transform(data['CellName'])
    # Save CellName encoder
    joblib.dump(le, 'cellname_encoder.joblib')
    
    # Convert Unusual to binary
    data['is_anomaly'] = (data['Unusual'] == 'Yes').astype(int)
    
    # Add default service type for ML_MATT (cellular data)
    data['service_type'] = 'CELLULAR'
    data['protocol'] = 'CELLULAR'
    
    return data

def preprocess_unsw(data):
    """Preprocess UNSW-NB15 dataset"""
    print("\nPreprocessing UNSW-NB15 dataset...")
    
    # Print unique services before mapping
    print("\nUnique services in UNSW dataset before mapping:")
    print(data['service'].value_counts())
    
    # Convert numeric columns
    numeric_columns = ['dur', 'spkts', 'dpkts', 'sbytes', 'dbytes', 'rate',
                      'sload', 'dload', 'sloss', 'dloss', 'sinpkt', 'dinpkt',
                      'sjit', 'djit', 'swin', 'stcpb', 'dtcpb', 'dwin', 'tcprtt',
                      'synack', 'ackdat', 'smean', 'dmean', 'trans_depth',
                      'response_body_len', 'ct_src_dport_ltm', 'ct_dst_sport_ltm',
                      'ct_ftp_cmd', 'ct_flw_http_mthd']
    
    data = convert_to_numeric(data, numeric_columns)
    
    # Map service types to broader categories
    service_mapping = {
        'ftp-data': 'FTP',
        'ftp': 'FTP',
        'ssh': 'SSH',
        'dns': 'DNS',
        'smtp': 'SMTP',
        'http': 'HTTP',
        'pop3': 'POP3',
        'imap': 'IMAP',
        'ssl': 'SSL',
        'snmp': 'SNMP',
        'dhcp': 'DHCP',
        'radius': 'RADIUS',
        'irc': 'IRC',
        '-': 'UNKNOWN'  # For unspecified services
    }
    
    # Apply service mapping with default for unknown services
    data['service_type'] = data['service'].map(lambda x: service_mapping.get(str(x).lower(), str(x).upper()))
    
    # Print unique services after mapping
    print("\nUnique services in UNSW dataset after mapping:")
    print(data['service_type'].value_counts())
    
    # Clean up protocol names
    data['protocol'] = data['proto'].str.upper()
    
    # Print unique protocols
    print("\nUnique protocols in UNSW dataset:")
    print(data['protocol'].value_counts())
    
    # Create and save encoders for categorical columns
    proto_le = LabelEncoder()
    service_le = LabelEncoder()
    state_le = LabelEncoder()
    
    data['proto_encoded'] = proto_le.fit_transform(data['proto'].astype(str))
    data['service_encoded'] = service_le.fit_transform(data['service'].astype(str))
    data['state_encoded'] = state_le.fit_transform(data['state'].astype(str))
    
    # Save encoders
    joblib.dump(proto_le, 'proto_encoder.joblib')
    joblib.dump(service_le, 'service_encoder.joblib')
    joblib.dump(state_le, 'state_encoder.joblib')
    
    # Create derived features
    data['bytes_ratio'] = np.where(data['dbytes'] == 0, 0, data['sbytes'] / data['dbytes'])
    data['packets_ratio'] = np.where(data['dpkts'] == 0, 0, data['spkts'] / data['dpkts'])
    data['total_bytes'] = data['sbytes'] + data['dbytes']
    data['total_packets'] = data['spkts'] + data['dpkts']
    
    # Convert label to binary
    data['is_anomaly'] = data['label'].astype(int)
    
    return data

def create_combined_features(mlmatt_data, unsw_data):
    """Create combined feature set from both datasets"""
    print("\nCreating combined features...")
    
    # Define feature groups
    feature_groups = {
        'traffic_metrics': {
            'mlmatt': ['meanThr_DL', 'meanThr_UL', 'maxThr_DL', 'maxThr_UL', 'throughput_ratio'],
            'unsw': ['sbytes', 'dbytes', 'total_bytes', 'bytes_ratio']
        },
        'resource_usage': {
            'mlmatt': ['PRBUsageUL', 'PRBUsageDL', 'total_PRB_usage', 'UL_DL_ratio'],
            'unsw': ['spkts', 'dpkts', 'total_packets', 'packets_ratio']
        },
        'connection_state': {
            'mlmatt': ['CellName_encoded'],
            'unsw': ['state_encoded', 'proto_encoded', 'service_encoded']
        }
    }
    
    # Initialize feature DataFrames
    mlmatt_features = pd.DataFrame()
    unsw_features = pd.DataFrame()
    
    # Process each feature group
    for group_name, features in feature_groups.items():
        # Create scaler for the group
        scaler = StandardScaler()
        
        # Process ML_MATT features if available
        if features['mlmatt'] and any(col in mlmatt_data.columns for col in features['mlmatt']):
            mlmatt_group = mlmatt_data[features['mlmatt']].copy()
            scaler.fit(mlmatt_group)
            mlmatt_features[f'{group_name}_score'] = scaler.transform(mlmatt_group).mean(axis=1)
            joblib.dump(scaler, f'{group_name}_scaler_mlmatt.joblib')
        
        # Create new scaler for UNSW features
        scaler_unsw = StandardScaler()
        
        # Process UNSW features if available
        if features['unsw'] and any(col in unsw_data.columns for col in features['unsw']):
            unsw_group = unsw_data[features['unsw']].copy()
            scaler_unsw.fit(unsw_group)
            unsw_features[f'{group_name}_score'] = scaler_unsw.transform(unsw_group).mean(axis=1)
            joblib.dump(scaler_unsw, f'{group_name}_scaler_unsw.joblib')
    
    # Add service information and labels
    mlmatt_features['service_type'] = mlmatt_data['service_type']
    mlmatt_features['protocol'] = mlmatt_data['protocol']
    mlmatt_features['is_anomaly'] = mlmatt_data['is_anomaly']
    
    unsw_features['service_type'] = unsw_data['service_type']
    unsw_features['protocol'] = unsw_data['protocol']
    unsw_features['is_anomaly'] = unsw_data['is_anomaly']
    
    return mlmatt_features, unsw_features

def combine_datasets(mlmatt_features, unsw_features):
    """Combine the standardized features from both datasets"""
    print("\nCombining datasets...")
    
    # Add source identifier
    mlmatt_features['data_source'] = 'ML_MATT'
    unsw_features['data_source'] = 'UNSW'
    
    # Combine datasets
    combined_data = pd.concat([mlmatt_features, unsw_features], ignore_index=True)
    
    # Save combined dataset
    combined_data.to_csv('combined_dataset.csv', index=False)
    print(f"Combined dataset shape: {combined_data.shape}")
    
    # Print summary statistics
    print("\nFeature Statistics:")
    print(combined_data.describe().to_string())
    
    # Print detailed distribution
    print("\nDetailed Distribution by Source and Service Type:")
    print(combined_data.groupby(['data_source', 'service_type', 'is_anomaly']).size().to_string())
    
    print("\nProtocol Distribution:")
    print(combined_data.groupby(['protocol', 'is_anomaly']).size().to_string())
    
    # Save detailed service type distribution
    service_stats = combined_data.groupby(['data_source', 'service_type', 'protocol', 'is_anomaly']).size().reset_index()
    service_stats.columns = ['data_source', 'service_type', 'protocol', 'is_anomaly', 'count']
    service_stats.to_csv('service_distribution.csv', index=False)
    
    return combined_data

def main():
    try:
        # Read datasets
        print("\nReading ML_MATT dataset...")
        mlmatt_train = read_csv_with_encoding('ML_MATT/ML-MATT-CompetitionQT1920_train.csv')
        
        print("\nReading UNSW-NB15 dataset...")
        unsw_train = read_csv_with_encoding('UNSW-NB15/UNSW_NB15_training-set.csv')
        
        # Preprocess datasets
        mlmatt_processed = preprocess_mlmatt(mlmatt_train)
        unsw_processed = preprocess_unsw(unsw_train)
        
        # Create standardized features
        mlmatt_features, unsw_features = create_combined_features(mlmatt_processed, unsw_processed)
        
        # Combine datasets
        combined_data = combine_datasets(mlmatt_features, unsw_features)
        
        # Save feature mapping documentation
        with open('feature_mapping.txt', 'w') as f:
            f.write("=== Feature Mapping Documentation ===\n\n")
            f.write("1. Traffic Metrics:\n")
            f.write("   - ML_MATT: Throughput metrics (DL/UL), ratios\n")
            f.write("   - UNSW: Byte counts, ratios\n\n")
            f.write("2. Resource Usage:\n")
            f.write("   - ML_MATT: PRB usage metrics\n")
            f.write("   - UNSW: Packet statistics\n\n")
            f.write("3. Connection State:\n")
            f.write("   - ML_MATT: Cell information\n")
            f.write("   - UNSW: Protocol, service, state\n\n")
            f.write("4. Service Information:\n")
            f.write("   - Service Type: The type of network service (HTTP, FTP, DNS, etc.)\n")
            f.write("   - Protocol: The network protocol (TCP, UDP, CELLULAR, etc.)\n\n")
            f.write("5. Anomaly Detection:\n")
            f.write("   - Binary classification (0: Normal, 1: Anomaly)\n")
            f.write("   - Source tracking for analysis\n")
        
        print("\nDataset combination complete. Results saved to:")
        print("1. combined_dataset.csv - Main dataset with all features")
        print("2. service_distribution.csv - Statistics about services and anomalies")
        print("3. feature_mapping.txt - Documentation of feature mappings")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        raise

if __name__ == "__main__":
    main() 