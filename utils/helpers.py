# utils/helpers.py (v2 - Warning Fix)
import sys
import os
import pandas as pd

# --- Add project root to Python path ---
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from utils.feature_extraction import extract_features_batch
except ImportError as e:
    print(f"❌ FATAL ERROR: Cannot import 'utils.feature_extraction'. {e}")
    sys.exit(1)

# --- This MUST match the order from train_model.py ---
FEATURE_NAMES = [
    "length", "upper", "lower", "digits", "symbols", 
    "entropy", "patterns", "diversity"
]

def extract_and_prepare(password):
    """
    Runs the full feature extraction and preparation pipeline
    for a single password.
    
    Returns:
        (dict, DataFrame): 
        (cleaned_features_dict, final_features_df)
        
    We no longer return the raw_vector_list, as that
    was the cause of the UserWarnings.
    """
    # 1. Extract 7 features
    features_list_7 = extract_features_batch([password])[0]
    
    # 2. Create DataFrame and clean NaNs
    features_dict_7 = dict(zip(FEATURE_NAMES[:7], features_list_7))
    features_df = pd.DataFrame([features_dict_7])
    features_df.fillna(0, inplace=True)
    cleaned_features_dict = features_df.iloc[0].to_dict()
    
    # 3. Engineer 'diversity' feature
    div_score = (
        (cleaned_features_dict['upper'] > 0) +
        (cleaned_features_dict['lower'] > 0) +
        (cleaned_features_dict['digits'] > 0) +
        (cleaned_features_dict['symbols'] > 0)
    )
    div_score = 1 if div_score == 0 else div_score
    cleaned_features_dict['diversity'] = div_score
    
    # 4. Create final DataFrame for MLP
    # This DataFrame has the all-important column names
    final_features_df = pd.DataFrame([cleaned_features_dict], columns=FEATURE_NAMES)
    
    return cleaned_features_dict, final_features_df