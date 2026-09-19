import pandas as pd
import joblib
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.model_selection import train_test_split
import shap
import json

def validate():
    print("Loading regression model...")
    model = joblib.load('models/model_regression_v1.pkl')
    
    print("Loading data...")
    # The implementation guide mentioned regression_training_data.csv, but the actual file is train.csv
    df = pd.read_csv('data/ml_training/train.csv')
    
    features = [
        "MonsoonIntensity", "TopographyDrainage", "RiverManagement", 
        "Deforestation", "Urbanization", "ClimateChange", "DamsQuality", 
        "Siltation", "AgriculturalPractices", "Encroachments", 
        "IneffectiveDisasterPreparedness", "DrainageSystems", 
        "CoastalVulnerability", "Landslides", "Watersheds", 
        "DeterioratingInfrastructure", "PopulationScore", "WetlandLoss", 
        "InadequatePlanning", "PoliticalFactors"
    ]
    target = "FloodProbability"
    
    X = df[features]
    y = df[target]
    
    print("Splitting data for evaluation (using test set)...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    print("Predicting...")
    y_pred = model.predict(X_test)
    
    r2 = r2_score(y_test, y_pred)
    mae = mean_absolute_error(y_test, y_pred)
    
    print(f"\n--- Validation Results ---")
    print(f"R-squared: {r2:.4f}")
    print(f"MAE:       {mae:.4f}")
    
    print("\nTesting SHAP explainability on a single row...")
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_test.iloc[0:1])
    print(f"Base value: {explainer.expected_value}")
    print(f"SHAP values for first row: {shap_values[0][:5]} (showing first 5)")
    print("--------------------------")
    print("Validation successful!")

if __name__ == "__main__":
    validate()
