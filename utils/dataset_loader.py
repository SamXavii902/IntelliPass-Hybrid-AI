import pandas as pd
import os

def load_dataset():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    file_path = os.path.join(project_root, 'data', 'password_dataset.csv')

    if not os.path.exists(file_path):
        print(f"❌ ERROR: Dataset file not found at {file_path}")
        return pd.DataFrame()
    try:
        df = pd.read_csv(file_path, names=['password', 'label'], header=None)
        if df.empty:
            print(f"⚠️ WARNING: Dataset file is empty at {file_path}")
            return df

        if 'password' not in df.columns or 'label' not in df.columns:
            print("❌ ERROR: Dataset must have 'password' and 'label' columns.")
            return pd.DataFrame()
            
        print(f"✅ Loaded dataset with {len(df)} samples.")
        return df

    except Exception as e:
        print(f"❌ ERROR: Failed to load dataset. Error: {e}")
        return pd.DataFrame()