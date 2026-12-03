import pandas as pd
import numpy as np
import joblib
import xgboost as xgb

def load_models():
    """Load the trained models and encoder"""
    print("Loading models...")
    anomaly_model = joblib.load('anomaly_detector.joblib')
    service_model = joblib.load('service_classifier.joblib')
    service_encoder = joblib.load('service_type_encoder.joblib')
    return anomaly_model, service_model, service_encoder

def predict_single_sample(anomaly_model, service_model, service_encoder, features):
    """Make predictions for a single sample"""
    # Feature names
    feature_names = ['traffic_metrics_score', 'resource_usage_score', 'connection_state_score']
    
    # Convert features to DataFrame with proper feature names
    X = pd.DataFrame([features], columns=feature_names)
    
    # Predict anomaly
    anomaly_prob = anomaly_model.predict_proba(X)[0]
    is_anomaly = anomaly_model.predict(X)[0]
    
    # Predict service type
    dmatrix = xgb.DMatrix(X, feature_names=feature_names)
    service_probs = service_model.predict(dmatrix)[0]
    service_idx = np.argmax(service_probs)
    service_type = service_encoder.inverse_transform([service_idx])[0]
    
    return {
        'is_anomaly': bool(is_anomaly),
        'anomaly_probability': float(anomaly_prob[1]),
        'service_type': service_type,
        'service_probability': float(service_probs[service_idx])
    }

def test_with_sample_data():
    """Test the models with some sample data points"""
    # Load models
    anomaly_model, service_model, service_encoder = load_models()
    
    # Load some test data from the combined dataset
    df = pd.read_csv('combined_dataset.csv')
    feature_columns = ['traffic_metrics_score', 'resource_usage_score', 'connection_state_score']
    
    # Select a variety of samples with both normal and anomalous traffic
    print("\nTesting with diverse sample data points...")
    
    # Function to get sample index
    def get_sample_index(service_type, is_anomaly):
        samples = df[(df['service_type'] == service_type) & (df['is_anomaly'] == is_anomaly)]
        if len(samples) > 0:
            return samples.index[0]
        return None
    
    # Test cases covering different services and anomaly states
    test_cases = [
        # Normal traffic samples
        ('Normal CELLULAR', 'CELLULAR', 0),
        ('Normal HTTP', 'HTTP', 0),
        ('Normal DNS', 'DNS', 0),
        ('Normal FTP', 'FTP', 0),
        ('Normal SMTP', 'SMTP', 0),
        ('Normal SSH', 'SSH', 0),
        
        # Anomalous traffic samples
        ('Anomalous HTTP', 'HTTP', 1),
        ('Anomalous DNS', 'DNS', 1),
        ('Anomalous FTP', 'FTP', 1),
        ('Anomalous SMTP', 'SMTP', 1),
        ('Anomalous POP3', 'POP3', 1),
        ('Anomalous UNKNOWN', 'UNKNOWN', 1),
        
        # Additional interesting cases
        ('Normal UNKNOWN', 'UNKNOWN', 0),
        ('Anomalous SSH', 'SSH', 1),
        ('Anomalous SNMP', 'SNMP', 1)
    ]
    
    # Test each sample
    for description, service_type, is_anomaly in test_cases:
        idx = get_sample_index(service_type, is_anomaly)
        if idx is not None:
            print(f"\nTesting {description}:")
            print("Actual values:")
            print(f"Service Type: {df.loc[idx, 'service_type']}")
            print(f"Is Anomaly: {bool(df.loc[idx, 'is_anomaly'])}")
            
            # Get features and their values
            features = df.loc[idx, feature_columns].values.tolist()
            print("Feature values:")
            for fname, fvalue in zip(feature_columns, features):
                print(f"{fname}: {fvalue:.3f}")
            
            # Make prediction
            print("\nModel Predictions:")
            result = predict_single_sample(anomaly_model, service_model, service_encoder, features)
            
            print(f"Predicted Service Type: {result['service_type']} (Confidence: {result['service_probability']:.2%})")
            print(f"Predicted Anomaly: {result['is_anomaly']} (Probability: {result['anomaly_probability']:.2%})")
            print("-" * 70)

def interactive_prediction():
    """Allow user to input custom values for prediction"""
    anomaly_model, service_model, service_encoder = load_models()
    
    print("\nEnter feature values (normalized scores between -3 and 3):")
    try:
        traffic_score = float(input("Traffic Metrics Score: "))
        resource_score = float(input("Resource Usage Score: "))
        connection_score = float(input("Connection State Score: "))
        
        features = [traffic_score, resource_score, connection_score]
        result = predict_single_sample(anomaly_model, service_model, service_encoder, features)
        
        print("\nPrediction Results:")
        print(f"Service Type: {result['service_type']} (Confidence: {result['service_probability']:.2%})")
        print(f"Is Anomaly: {result['is_anomaly']} (Probability: {result['anomaly_probability']:.2%})")
        
    except ValueError:
        print("Invalid input! Please enter numeric values.")

def main():
    print("Network Traffic Analyzer")
    print("=" * 50)
    
    while True:
        print("\nChoose an option:")
        print("1. Test with sample data points")
        print("2. Enter custom values for prediction")
        print("3. Exit")
        
        choice = input("\nEnter your choice (1-3): ")
        
        if choice == '1':
            test_with_sample_data()
        elif choice == '2':
            interactive_prediction()
        elif choice == '3':
            print("\nExiting...")
            break
        else:
            print("Invalid choice! Please enter 1, 2, or 3.")

if __name__ == "__main__":
    main() 