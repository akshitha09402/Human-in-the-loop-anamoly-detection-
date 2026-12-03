import pandas as pd
import numpy as np
import joblib
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import roc_curve, auc
import xgboost as xgb

def load_models():
    """Load the trained models and encoders"""
    print("Loading models and encoders...")
    anomaly_model = joblib.load('anomaly_detector.joblib')
    service_model = joblib.load('service_classifier.joblib')
    service_encoder = joblib.load('service_type_encoder.joblib')
    return anomaly_model, service_model, service_encoder

def evaluate_anomaly_detection(model, X_test, y_test):
    """Evaluate the anomaly detection model"""
    print("\nEvaluating Anomaly Detection Model...")
    
    # Get predictions and probabilities
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    
    # Calculate and plot ROC curve
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    roc_auc = auc(fpr, tpr)
    
    plt.figure(figsize=(10, 6))
    plt.plot(fpr, tpr, color='darkorange', lw=2, label=f'ROC curve (AUC = {roc_auc:.2f})')
    plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title('ROC Curve - Anomaly Detection (Test Set)')
    plt.legend(loc="lower right")
    plt.savefig('test_anomaly_detection_roc.png')
    plt.close()
    
    # Print classification report
    print("\nAnomaly Detection Classification Report:")
    print(classification_report(y_test, y_pred))
    
    return y_pred, y_prob

def evaluate_service_classification(model, encoder, X_test, y_test):
    """Evaluate the service classification model"""
    print("\nEvaluating Service Classification Model...")
    
    # Convert test data to DMatrix
    dtest = xgb.DMatrix(X_test)
    
    # Get predictions
    y_prob = model.predict(dtest)
    y_pred = np.argmax(y_prob, axis=1)
    
    # Convert numeric predictions back to service names
    y_pred_service = encoder.inverse_transform(y_pred)
    y_test_service = encoder.inverse_transform(y_test)
    
    # Print classification report
    print("\nService Classification Report:")
    print(classification_report(y_test_service, y_pred_service))
    
    # Create confusion matrix
    cm = confusion_matrix(y_test_service, y_pred_service)
    service_labels = encoder.classes_
    
    # Plot confusion matrix
    plt.figure(figsize=(15, 12))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=service_labels,
                yticklabels=service_labels)
    plt.title('Service Classification Confusion Matrix (Test Set)')
    plt.xlabel('Predicted')
    plt.ylabel('True')
    plt.xticks(rotation=45)
    plt.yticks(rotation=45)
    plt.tight_layout()
    plt.savefig('test_service_classification_cm.png')
    plt.close()
    
    return y_pred_service, y_prob

def analyze_misclassifications(X_test, y_true_anomaly, y_pred_anomaly, 
                             y_true_service, y_pred_service, data_source):
    """Analyze misclassified samples"""
    print("\nAnalyzing Misclassifications...")
    
    # Combine predictions and true values
    results = pd.DataFrame({
        'Data_Source': data_source,
        'True_Anomaly': y_true_anomaly,
        'Pred_Anomaly': y_pred_anomaly,
        'True_Service': y_true_service,
        'Pred_Service': y_pred_service,
        'Traffic_Score': X_test['traffic_metrics_score'],
        'Resource_Score': X_test['resource_usage_score'],
        'Connection_Score': X_test['connection_state_score']
    })
    
    # Find misclassified samples
    results['Anomaly_Error'] = results['True_Anomaly'] != results['Pred_Anomaly']
    results['Service_Error'] = results['True_Service'] != results['Pred_Service']
    
    # Analyze misclassifications by data source and service type
    print("\nAnomaly Detection Errors by Data Source:")
    print(results.groupby(['Data_Source', 'Anomaly_Error']).size().unstack())
    
    print("\nService Classification Errors by Data Source:")
    print(results.groupby(['Data_Source', 'Service_Error']).size().unstack())
    
    print("\nMost Problematic Service Types (Anomaly Detection):")
    service_anomaly_errors = results[results['Anomaly_Error']].groupby('True_Service').size()
    print(service_anomaly_errors.sort_values(ascending=False))
    
    print("\nMost Problematic Service Types (Service Classification):")
    service_class_errors = results[results['Service_Error']].groupby('True_Service').size()
    print(service_class_errors.sort_values(ascending=False))
    
    # Save detailed error analysis
    results.to_csv('test_prediction_analysis.csv', index=False)
    
    return results

def main():
    try:
        # Load test data
        print("Loading combined test dataset...")
        test_data = pd.read_csv('combined_test_dataset.csv')
        
        # Prepare features and targets
        feature_columns = ['traffic_metrics_score', 'resource_usage_score', 'connection_state_score']
        X_test = test_data[feature_columns]
        y_test_anomaly = test_data['is_anomaly']
        
        # Load service encoder and encode service types
        _, _, service_encoder = load_models()
        y_test_service = service_encoder.transform(test_data['service_type'])
        
        # Load and evaluate models
        anomaly_model, service_model, _ = load_models()
        
        # Evaluate anomaly detection
        y_pred_anomaly, y_prob_anomaly = evaluate_anomaly_detection(
            anomaly_model, X_test, y_test_anomaly
        )
        
        # Evaluate service classification
        y_pred_service, y_prob_service = evaluate_service_classification(
            service_model, service_encoder, X_test, y_test_service
        )
        
        # Analyze misclassifications
        analysis_results = analyze_misclassifications(
            test_data, y_test_anomaly, y_pred_anomaly,
            test_data['service_type'], y_pred_service,
            test_data['data_source']
        )
        
        print("\nEvaluation complete! Results have been saved to:")
        print("1. test_anomaly_detection_roc.png - ROC curve for anomaly detection")
        print("2. test_service_classification_cm.png - Confusion matrix for service classification")
        print("3. test_prediction_analysis.csv - Detailed analysis of predictions")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        raise

if __name__ == "__main__":
    main() 