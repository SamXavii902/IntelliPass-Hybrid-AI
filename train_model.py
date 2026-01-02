# train_model.py (v5 - Training on 'diversity')
import pandas as pd
import joblib
import os
import sys

# --- Scikit-learn Imports ---
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix

# --- Add project root to Python path ---
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# --- Configuration ---
INPUT_FILE = "outputs/extracted_features.csv"
MODEL_SAVE_PATH = "models/intellipass_mlp.pkl"

# --- !! UPDATED FEATURE SET !! ---
# 'breached' is GONE. 'diversity' is IN.
FEATURE_COLUMNS = [
    "length", "upper", "lower", "digits", "symbols", 
    "entropy", "patterns", "diversity"  # <-- NEW FEATURE
]
LABEL_COLUMN = "label"


def train_model():
    """
    Loads the extracted features, trains a multi-class MLPClassifier,
    and saves the model and preprocessors.
    """
    print("🔹 IntelliPass – Phase 3: Model Training (v2) 🔹\n")
    print(f"Training on new feature set: {FEATURE_COLUMNS}\n")

    # --- 1. Load Data ---
    print(f"Loading features from {INPUT_FILE}...")
    print("This may take a moment for a 10-million-row file...")
    
    # --- !! UPDATED DTYPE MAP !! ---
    dtype_map = {
        'length': 'float',
        'upper': 'float',
        'lower': 'float',
        'digits': 'float',
        'symbols': 'float',
        'entropy': 'float',
        'patterns': 'float',
        'label': 'str',
        'diversity': 'float' # <-- NEW FEATURE
    }

    try:
        use_cols = FEATURE_COLUMNS + [LABEL_COLUMN]
        
        df = pd.read_csv(
            INPUT_FILE, 
            usecols=use_cols,
            dtype=dtype_map
        )
        
    except Exception as e:
        print(f"❌ CRITICAL: Failed to load {INPUT_FILE}. Error: {e}")
        print("Did you re-run main.py (v5) to generate the new 'diversity' feature?")
        return
        
    df.dropna(inplace=True)
    
    if df.empty:
        print(f"❌ CRITICAL: No data to train on in {INPUT_FILE}.")
        return

    print(f"Successfully loaded {len(df):,} samples.")

    # --- 2. Preprocessing ---
    print("Preprocessing data...")
    
    X = df[FEATURE_COLUMNS]
    y = df[LABEL_COLUMN]

    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    
    class_names = list(label_encoder.classes_)
    print(f"Found {len(class_names)} classes: {class_names}")

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # --- 3. Split Data ---
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y_encoded, test_size=0.20, random_state=42, stratify=y_encoded
    )
    print(f"Data split: {len(X_train):,} train samples, {len(X_test):,} test samples.")

    # --- 4. Train MLP Classifier ---
    print("\nTraining MLPClassifier...")
    print("This will take a long time. Progress will be printed below:")

    model = MLPClassifier(
        hidden_layer_sizes=(100, 50),
        max_iter=200,
        random_state=42,
        verbose=True,
        early_stopping=True,
        n_iter_no_change=10
    )

    model.fit(X_train, y_train)
    print("✅ Model training complete.\n")

    # --- 5. Evaluate Model ---
    print("--- Model Evaluation (v2) ---")
    y_pred = model.predict(X_test)
    
    accuracy = accuracy_score(y_test, y_pred)
    print(f"Accuracy: {accuracy * 100:.2f}%")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=class_names))

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, y_pred))

    # --- 6. Save Model & Preprocessors ---
    print(f"\nSaving model and preprocessors to {MODEL_SAVE_PATH}...")
    
    model_payload = {
        'model': model,
        'scaler': scaler,
        'label_encoder': label_encoder
    }
    
    os.makedirs(os.path.dirname(MODEL_SAVE_PATH), exist_ok=True)
    joblib.dump(model_payload, MODEL_SAVE_PATH)
    
    print("✅ Model saved successfully.")
    print("--- Phase 3 (v2) Complete ---")

if __name__ == "__main__":
    train_model()