import sys
import joblib
import os
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

try:
    from utils.fuzzy_logic import calculate_fuzzy_strength
    from utils.breach_checker import load_breach_list, check_if_breached
    from utils.suggestions import get_improvement_suggestions
    from utils.heatmap import show_password_heatmap
    from utils.helpers import extract_and_prepare, FEATURE_NAMES
except ImportError as e:
    print(f"❌ ERROR: Failed to import a required module.")
    print(f"Details: {e}")
    print("Please ensure all utils .py files exist and 'colorama' & 'scikit-fuzzy' are installed.")
    sys.exit(1)


# --- Configuration ---
MODEL_PATH = "models/intellipass_mlp.pkl"
PASSWORD_HISTORY_FILE = "outputs/password_history.txt"
PASSWORD_HISTORY_LIMIT = 5
# FEATURE_NAMES is now imported from helpers

# --- FINAL AGGREGATOR LOGIC ---
MLP_LABEL_TO_SCORE_MAP = {
    'pwlds_very_weak': 0.1,    'pwlds_weak': 0.25,
    'pwlds_average': 0.45,   'pwlds_strong': 0.6,
    'pwlds_very_strong': 0.75
}

def get_final_verdict(score, is_breached):
    if is_breached:
        return "🔴 Very Weak (BREACHED!)"
    if score < 0.2:   return "🔴 Very Weak"
    elif score < 0.3: return "🟠 Weak"
    elif score < 0.45:return "🟡 Medium"
    elif score < 0.60:return "🟢 Strong"
    else:             return "🔵 Very Strong"

# --- MAIN PREDICTION FUNCTION ---
def predict_password(new_password, old_passwords_list, breach_list_loaded):
    """
    Runs the full hybrid analysis pipeline and prints a polished report.
    """
    
    # --- 1. Load Model ---
    try:
        payload = joblib.load(MODEL_PATH)
        model = payload['model']
        scaler = payload['scaler']
        encoder = payload['label_encoder']
    except Exception as e:
        print(f"❌ ERROR: Failed to load model. File may be corrupt. Error: {e}")
        return

    # --- 2. Extract & Prepare Features ---
    try:
        new_features_dict, new_features_df = extract_and_prepare(new_password)
    except Exception as e:
        print(f"❌ ERROR: Failed to extract features for new password. Error: {e}")
        return

    # --- 3. Similarity Analysis ---
    print("\n--- 📈 Similarity Analysis ---")
    max_similarity = 0.0
    if old_passwords_list:
        try:
            new_scaled = scaler.transform(new_features_df)
            similarities = []
            for old_pw in old_passwords_list:
                _, old_features_df = extract_and_prepare(old_pw)
                old_scaled = scaler.transform(old_features_df)
                similarity = cosine_similarity(new_scaled, old_scaled)[0][0]
                similarities.append(similarity)
            
            max_similarity = max(similarities)
            
            if max_similarity > 0.95:
                print(f"⚠️ DANGER! {max_similarity*100:.0f}% similar to a recent password.")
            elif max_similarity > 0.70:
                print(f"⚪ Notice: {max_similarity*100:.0f}% similar to a recent password.")
            else:
                print(f"✅ Your new password is very different from your recent history.")
        except Exception:
            pass # Failsafe
    else:
        print("⚪ No previous passwords on file to compare against.")

    # --- 4. Breach Intelligence ---
    print("\n--- 🛡️ Breach Intelligence ---")
    is_password_breached = check_if_breached(new_password) if breach_list_loaded else False
    if is_password_breached:
        print("⚠️ DANGER! Found in a known data breach.")
    else:
        print("✅ No match found in our 14.3M breach list.")
    
    # --- 5. Hybrid Model Analysis ---
    scaled_features = scaler.transform(new_features_df)
    prediction_encoded = model.predict(scaled_features)
    prediction_label = encoder.inverse_transform(prediction_encoded)[0]
    mlp_score = MLP_LABEL_TO_SCORE_MAP.get(prediction_label, 0.5)

    fuzzy_score_10 = calculate_fuzzy_strength(new_features_dict)
    final_fuzzy_score = fuzzy_score_10 / 10.0

    final_score = min(mlp_score, final_fuzzy_score)
    if is_password_breached: final_score = 0.0 
    
    # --- !! THIS IS THE KEY !! ---
    # We must get the *final string* first, so we can pass it
    # to the suggestion generator.
    final_verdict_str = get_final_verdict(final_score, is_password_breached)

    # --- 6. Final Verdict ---
    print("\n" + "="*60)
    print(" 🚀              IntelliPass Analysis Report              🚀")
    print("="*60)
    
    print(f"\nPassword: \t{new_password}")
    print(f"Final Verdict: \t{final_verdict_str}")
    print(f"Final Score: \t{final_score:.2f} / 1.00")

    print("\n--- 📊 Character-by-Character Analysis ---")
    try:
        show_password_heatmap(new_password)
    except Exception as e:
        print(f"❌ ERROR: Could not generate terminal heatmap: {e}")

    print("\n--- 🧠 Security Audit ---")
    print(f"Breach Status: \t{'⚠️ DANGER! Found in a known data breach.' if is_password_breached else '✅ No match found in our 14.3M breach list.'}")
    if max_similarity > 0.95:
        print(f"History Check: \t⚠️ DANGER! {max_similarity*100:.0f}% similar to a recent password.")
    else:
        print(f"History Check: \t{'✅ Looks very different from recent passwords.' if max_similarity > 0.0 else '⚪ No password history to compare against.'}")

    print("\n--- 🤖 Model Insights ---")
    print(f"MLP (Data) View: \t{prediction_label} (Score: {mlp_score:.2f})")
    print(f"Fuzzy (Rules) View: \t{final_fuzzy_score:.2f} (Confidence: {final_fuzzy_score*100:.0f}%)")
    
    print("\n--- 💡 Improvement Suggestions ---")
    
    # --- !! FINAL CHANGE: Pass 'final_verdict_str' !! ---
    suggestions_text, variants = get_improvement_suggestions(
        new_password, 
        new_features_dict, 
        old_passwords_list, 
        scaler,
        final_verdict_str # <-- Pass the final verdict to the coach
    )
    
    print(suggestions_text)
    if variants:
        print("\n   Try one of these generated alternatives:")
        for v in variants:
            print(f"   > {v}")
    
    print("\n" + "="*60)
    
    # --- 7. Save History ---
    try:
        os.makedirs('outputs', exist_ok=True)
        updated_history = [new_password] + old_passwords_list
        updated_history = updated_history[:PASSWORD_HISTORY_LIMIT]
        with open(PASSWORD_HISTORY_FILE, 'w', encoding='utf-8') as f:
            f.write("\n".join(updated_history))
    except Exception as e:
        print(f"\nWarning: Could not save password history file: {e}")

if __name__ == "__main__":
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    breach_list_loaded = load_breach_list()
    
    old_passwords = []
    if os.path.exists(PASSWORD_HISTORY_FILE):
        try:
            with open(PASSWORD_HISTORY_FILE, 'r', encoding='utf-8') as f:
                old_passwords = [line.strip() for line in f.readlines() if line.strip()]
        except Exception:
            pass 
            
    if len(sys.argv) > 1:
        new_password = " ".join(sys.argv[1:])
        predict_password(new_password, old_passwords, breach_list_loaded)
    else:
        print("\nUsage: python predict.py \"your-password-to-check\"")
        print("Example: python predict.py \"MyStr0ngP@ssw0rd!\"")