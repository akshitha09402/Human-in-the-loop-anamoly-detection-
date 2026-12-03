import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix
import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier
import lightgbm as lgb
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import roc_curve, auc

def load_and_prepare_data():
    """Load and prepare the dataset for training"""
    print("Loading dataset...")
    df = pd.read_csv('combined_dataset.csv')
    
    # Prepare features
    feature_columns = ['traffic_metrics_score', 'resource_usage_score', 'connection_state_score']
    X = df[feature_columns]
    
    # Prepare targets
    y_anomaly = df['is_anomaly']
    
    # Encode service types
    le = LabelEncoder()
    y_service = le.fit_transform(df['service_type'])
    
    # Save label encoder for later use
    joblib.dump(le, 'service_type_encoder.joblib')
    
    # Split data
    X_train, X_test, y_anomaly_train, y_anomaly_test, y_service_train, y_service_test = train_test_split(
        X, y_anomaly, y_service, test_size=0.2, random_state=42, stratify=y_service
    )
    
    return (X_train, X_test, y_anomaly_train, y_anomaly_test, 
            y_service_train, y_service_test, le.classes_)

def train_anomaly_detector(X_train, X_test, y_train, y_test):
    """Train the anomaly detection model"""
    print("\nTraining Anomaly Detection Model...")
    
    # Initialize LightGBM classifier for anomaly detection
    anomaly_model = lgb.LGBMClassifier(
        n_estimators=1000,
        learning_rate=0.1,
        max_depth=7,
        num_leaves=31,
        class_weight='balanced',
        random_state=42,
        verbose=-1
    )
    
    # Create evaluation set
    eval_set = [(X_test, y_test)]
    
    # Train the model
    anomaly_model.fit(
        X_train, y_train,
        eval_set=eval_set,
        eval_metric='auc',
        callbacks=[
            lgb.early_stopping(50),
            lgb.log_evaluation(100)
        ]
    )
    
    # Make predictions
    y_pred = anomaly_model.predict(X_test)
    y_pred_proba = anomaly_model.predict_proba(X_test)
    
    # Print classification report
    print("\nAnomaly Detection Results:")
    print(classification_report(y_test, y_pred))
    
    # Plot ROC curve
    fpr, tpr, _ = roc_curve(y_test, y_pred_proba[:, 1])
    roc_auc = auc(fpr, tpr)
    
    plt.figure(figsize=(10, 6))
    plt.plot(fpr, tpr, color='darkorange', lw=2, label=f'ROC curve (AUC = {roc_auc:.2f})')
    plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title('ROC Curve - Anomaly Detection')
    plt.legend(loc="lower right")
    plt.savefig('anomaly_detection_roc.png')
    plt.close()
    
    return anomaly_model

def train_service_classifier(X_train, X_test, y_train, y_test, service_classes):
    """Train the service type classifier"""
    print("\nTraining Service Type Classifier...")
    
    # Create DMatrix for XGBoost
    dtrain = xgb.DMatrix(X_train, label=y_train)
    dtest = xgb.DMatrix(X_test, label=y_test)
    
    # Set parameters
    params = {
        'objective': 'multi:softprob',
        'num_class': len(service_classes),
        'max_depth': 7,
        'eta': 0.1,
        'tree_method': 'hist',
        'eval_metric': 'mlogloss'
    }
    
    # Train model with early stopping
    print("Training XGBoost model...")
    model = xgb.train(
        params,
        dtrain,
        num_boost_round=1000,
        evals=[(dtest, 'test')],
        early_stopping_rounds=50,
        verbose_eval=100
    )
    
    # Make predictions
    y_pred = model.predict(dtest)
    y_pred_labels = np.argmax(y_pred, axis=1)
    
    # Print classification report
    print("\nService Type Classification Results:")
    print(classification_report(y_test, y_pred_labels, target_names=service_classes))
    
    # Plot confusion matrix
    plt.figure(figsize=(15, 10))
    cm = confusion_matrix(y_test, y_pred_labels)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=service_classes,
                yticklabels=service_classes)
    plt.title('Service Type Classification - Confusion Matrix')
    plt.xlabel('Predicted')
    plt.ylabel('True')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig('service_classification_cm.png')
    plt.close()
    
    return model

def analyze_feature_importance(anomaly_model, service_model, feature_names):
    """Analyze and plot feature importance"""
    # Anomaly detection feature importance
    plt.figure(figsize=(10, 6))
    anomaly_importance = pd.Series(anomaly_model.feature_importances_, index=feature_names)
    anomaly_importance.sort_values(ascending=True).plot(kind='barh')
    plt.title('Feature Importance - Anomaly Detection')
    plt.tight_layout()
    plt.savefig('anomaly_feature_importance.png')
    plt.close()
    
    # Service classification feature importance
    plt.figure(figsize=(10, 6))
    importance_scores = service_model.get_score(importance_type='weight')
    service_importance = pd.Series(
        [importance_scores.get(f'f{i}', 0) for i in range(len(feature_names))],
        index=feature_names
    )
    service_importance.sort_values(ascending=True).plot(kind='barh')
    plt.title('Feature Importance - Service Classification')
    plt.tight_layout()
    plt.savefig('service_feature_importance.png')
    plt.close()

def main():
    # Load and prepare data
    print("Starting model training process...")
    X_train, X_test, y_anomaly_train, y_anomaly_test, y_service_train, y_service_test, service_classes = load_and_prepare_data()
    
    # Train models
    anomaly_model = train_anomaly_detector(X_train, X_test, y_anomaly_train, y_anomaly_test)
    service_model = train_service_classifier(X_train, X_test, y_service_train, y_service_test, service_classes)
    
    # Analyze feature importance
    feature_names = ['Traffic Metrics', 'Resource Usage', 'Connection State']
    analyze_feature_importance(anomaly_model, service_model, feature_names)
    
    # Save models
    print("\nSaving models...")
    joblib.dump(anomaly_model, 'anomaly_detector.joblib')
    joblib.dump(service_model, 'service_classifier.joblib')
    
    print("\nTraining complete! Models and visualizations have been saved.")
    print("Files generated:")
    print("1. anomaly_detector.joblib - Anomaly detection model")
    print("2. service_classifier.joblib - Service classification model")
    print("3. service_type_encoder.joblib - Service type label encoder")
    print("4. anomaly_detection_roc.png - ROC curve for anomaly detection")
    print("5. service_classification_cm.png - Confusion matrix for service classification")
    print("6. anomaly_feature_importance.png - Feature importance for anomaly detection")
    print("7. service_feature_importance.png - Feature importance for service classification")

if __name__ == "__main__":
    main() 