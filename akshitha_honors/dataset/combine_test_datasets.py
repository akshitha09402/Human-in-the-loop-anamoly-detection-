import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
import joblib
from collections import defaultdict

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

def preprocess_mlmatt_test(data):
    """Preprocess ML_MATT test dataset"""
    print("\nPreprocessing ML_MATT test dataset...")
    
    # Convert numeric columns
    numeric_columns = ['PRBUsageUL', 'PRBUsageDL', 'meanThr_DL', 'meanThr_UL', 
                      'maxThr_DL', 'maxThr_UL', 'meanUE_DL', 'meanUE_UL', 
                      'maxUE_DL', 'maxUE_UL', 'maxUE_UL+DL']
    
    data = convert_to_numeric(data, numeric_columns)
    
    # Create derived features
    data['total_PRB_usage'] = data['PRBUsageUL'] + data['PRBUsageDL']
    data['UL_DL_ratio'] = np.where(data['PRBUsageDL'] == 0, 0, data['PRBUsageUL'] / data['PRBUsageDL'])
    data['throughput_ratio'] = np.where(data['meanThr_DL'] == 0, 0, data['meanThr_UL'] / data['meanThr_DL'])
    
    # Load the CellName encoder from training
    le = joblib.load('cellname_encoder.joblib')
    data['CellName_encoded'] = le.transform(data['CellName'])
    
    # For test data, we'll use the anomaly detector to predict anomalies
    print("\nPredicting anomalies for ML_MATT test data...")
    anomaly_model = joblib.load('anomaly_detector.joblib')
    
    # Prepare features for anomaly detection
    feature_columns = ['total_PRB_usage', 'UL_DL_ratio', 'throughput_ratio']
    X_test = data[feature_columns]
    
    # Predict anomalies
    data['is_anomaly'] = anomaly_model.predict(X_test)
    
    # Add default service type for ML_MATT (cellular data)
    data['service_type'] = 'CELLULAR'
    data['protocol'] = 'CELLULAR'
    
    return data

def preprocess_unsw_test(data):
    """Preprocess UNSW-NB15 test dataset"""
    print("\nPreprocessing UNSW-NB15 test dataset...")
    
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
    
    # Clean up protocol names
    data['protocol'] = data['proto'].str.upper()
    
    # Load encoders
    proto_le = joblib.load('proto_encoder.joblib')
    service_le = joblib.load('service_encoder.joblib')
    state_le = joblib.load('state_encoder.joblib')
    
    # Handle unseen categories by mapping them to a special "UNKNOWN" category
    def transform_with_unknown(encoder, values):
        try:
            return encoder.transform(values)
        except ValueError as e:
            # Get the known classes
            known_classes = set(encoder.classes_)
            # Map unknown values to "UNKNOWN" or the last class index
            values_array = np.array(values)
            result = np.zeros(len(values), dtype=int)
            for i, val in enumerate(values):
                if val in known_classes:
                    result[i] = encoder.transform([val])[0]
                else:
                    result[i] = len(known_classes) - 1  # Use the last index for unknown
            return result
    
    # Transform categorical features with unknown handling
    data['proto_encoded'] = transform_with_unknown(proto_le, data['proto'].astype(str))
    data['service_encoded'] = transform_with_unknown(service_le, data['service'].astype(str))
    data['state_encoded'] = transform_with_unknown(state_le, data['state'].astype(str))
    
    # Create derived features
    data['bytes_ratio'] = np.where(data['dbytes'] == 0, 0, data['sbytes'] / data['dbytes'])
    data['packets_ratio'] = np.where(data['dpkts'] == 0, 0, data['spkts'] / data['dpkts'])
    data['total_bytes'] = data['sbytes'] + data['dbytes']
    data['total_packets'] = data['spkts'] + data['dpkts']
    
    # Convert label to binary
    data['is_anomaly'] = data['label'].astype(int)
    
    return data

def create_combined_test_features(mlmatt_data, unsw_data):
    """Create combined feature set from both test datasets"""
    print("\nCreating combined test features...")
    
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
        # Load scalers for this group
        mlmatt_scaler = joblib.load(f'{group_name}_scaler_mlmatt.joblib')
        unsw_scaler = joblib.load(f'{group_name}_scaler_unsw.joblib')
        
        # Process ML_MATT features if available
        if features['mlmatt'] and any(col in mlmatt_data.columns for col in features['mlmatt']):
            mlmatt_group = mlmatt_data[features['mlmatt']].copy()
            mlmatt_features[f'{group_name}_score'] = mlmatt_scaler.transform(mlmatt_group).mean(axis=1)
        
        # Process UNSW features if available
        if features['unsw'] and any(col in unsw_data.columns for col in features['unsw']):
            unsw_group = unsw_data[features['unsw']].copy()
            unsw_features[f'{group_name}_score'] = unsw_scaler.transform(unsw_group).mean(axis=1)
    
    # Add service information and labels
    mlmatt_features['service_type'] = mlmatt_data['service_type']
    mlmatt_features['protocol'] = mlmatt_data['protocol']
    mlmatt_features['is_anomaly'] = mlmatt_data['is_anomaly']
    
    unsw_features['service_type'] = unsw_data['service_type']
    unsw_features['protocol'] = unsw_data['protocol']
    unsw_features['is_anomaly'] = unsw_data['is_anomaly']
    
    return mlmatt_features, unsw_features

def combine_test_datasets(mlmatt_features, unsw_features):
    """Combine the standardized features from both test datasets"""
    print("\nCombining test datasets...")
    
    # Add source identifier
    mlmatt_features['data_source'] = 'ML_MATT'
    unsw_features['data_source'] = 'UNSW'
    
    # Combine datasets
    combined_data = pd.concat([mlmatt_features, unsw_features], ignore_index=True)
    
    # Save combined test dataset
    combined_data.to_csv('combined_test_dataset.csv', index=False)
    print(f"Combined test dataset shape: {combined_data.shape}")
    
    # Print summary statistics
    print("\nFeature Statistics:")
    print(combined_data.describe().to_string())
    
    # Print detailed distribution
    print("\nDetailed Distribution by Source and Service Type:")
    print(combined_data.groupby(['data_source', 'service_type', 'is_anomaly']).size().to_string())
    
    print("\nProtocol Distribution:")
    print(combined_data.groupby(['protocol', 'is_anomaly']).size().to_string())
    
    return combined_data

def main():
    try:
        # Read test datasets
        print("\nReading ML_MATT test dataset...")
        mlmatt_test = read_csv_with_encoding('ML_MATT/ML-MATT-CompetitionQT1920_test (1).csv')
        
        print("\nReading UNSW-NB15 test dataset...")
        unsw_test = read_csv_with_encoding('UNSW-NB15/UNSW_NB15_testing-set.csv')
        
        # Preprocess test datasets
        mlmatt_processed = preprocess_mlmatt_test(mlmatt_test)
        unsw_processed = preprocess_unsw_test(unsw_test)
        
        # Create standardized features
        mlmatt_features, unsw_features = create_combined_test_features(mlmatt_processed, unsw_processed)
        
        # Combine test datasets
        combined_data = combine_test_datasets(mlmatt_features, unsw_features)
        
        print("\nTest dataset combination complete. Results saved to:")
        print("1. combined_test_dataset.csv - Combined test dataset ready for model evaluation")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        raise

if __name__ == "__main__":
    main() 