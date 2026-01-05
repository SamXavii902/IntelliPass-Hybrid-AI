# utils/suggestions.py (v10 - "Final Failsafe" Fix)
import random
import os
import sys
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

# --- Add project root to Python path ---
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from utils.breach_checker import breached_password_set
    from utils.helpers import extract_and_prepare
except ImportError:
    print("Warning: Failed to import helpers. Suggestions may be limited.")
    breached_password_set = set() 
    def extract_and_prepare(p): return {}, None, [] # Return 3 items for compatibility

# --- Configuration ---
SYMBOLS = "!@#$%^&*-=_+?"
NUMBERS = "0123456789"
UPPERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LOWERS = "abcdefghijklmnopqrstuvwxyz"
L33T_MAP = {
    'a': '@', 'e': '3', 'o': '0', 's': '$', 'i': '1', 't': '7', 'l': '1'
}
SIMILARITY_THRESHOLD = 0.90 

# --- Word List for Failsafe Passphrase ---
WORD_LIST = [
    'sky','fox','sun','moon','star','tree','rock','bird','frog','dog','cat','hat',
    'cup','key','pen','pin','bus','car','van','box','bag','map','jam','gem',
    'blue','red','green','pink','warm','cold','dark','fast','slow','big','art',
    'jump','run','fly','swim','spin','play','work','rest','walk','talk','sing'
]

# --- Generator Functions (helpers) ---

def _find_breached_substrings(password):
    """Finds breached substrings (4-12 chars) in the password."""
    words_found = []
    n = len(password)
    for length in range(12, 3, -1):
        if n < length: continue
        for i in range(n - length + 1):
            substring = password[i:i+length]
            if substring.lower() in breached_password_set:
                words_found.append(substring)
                return words_found
    return words_found

def _is_too_similar(new_variant, old_passwords_list, scaler):
    """
    Checks if a new variant is > 90% similar to any password
    in the user's history.
    """
    if not old_passwords_list:
        return False 

    try:
        _, new_features_df = extract_and_prepare(new_variant)
        new_scaled_vector = scaler.transform(new_features_df)
        
        for old_pw in old_passwords_list:
            _, old_features_df = extract_and_prepare(old_pw)
            old_scaled_vector = scaler.transform(old_features_df)
            
            similarity = cosine_similarity(new_scaled_vector, old_scaled_vector)[0][0]
            
            if similarity > SIMILARITY_THRESHOLD:
                return True 
                
    except Exception:
        return False # Failsafe
    return False

def _mutate_l33t(pw):
    chars = list(pw)
    l33t_options = [i for i, c in enumerate(chars) if c.lower() in L33T_MAP]
    if l33t_options:
        i = random.choice(l33t_options)
        chars[i] = L33T_MAP[chars[i].lower()]
    return "".join(chars)

def _mutate_insert_symbol(pw):
    pos = random.randint(1, len(pw) - 1) if len(pw) > 1 else 1
    return pw[:pos] + random.choice(SYMBOLS) + pw[pos:]

def _mutate_insert_number(pw):
    pos = random.randint(1, len(pw) - 1) if len(pw) > 1 else 1
    return pw[:pos] + random.choice(NUMBERS) + pw[pos:]

def _mutate_add_suffix(pw):
    return pw + random.choice(NUMBERS) + random.choice(SYMBOLS)
    
def _mutate_toggle_case(pw):
    chars = list(pw)
    letter_options = [i for i, c in enumerate(chars) if c.isalpha()]
    if letter_options:
        i = random.choice(letter_options)
        chars[i] = chars[i].upper() if chars[i].islower() else chars[i].lower()
    return "".join(chars)

def get_improvement_suggestions(password, features_dict, old_passwords_list, scaler, final_verdict_str):

    if final_verdict_str == "🔵 Very Strong":
        return "✅ This is a very strong password. No immediate suggestions.", []

    # 2. If not, build the list of text suggestions
    suggestions = []
    mutation_menu = [] # This will hold the *functions* to fix weaknesses
    
    has_upper = features_dict['upper'] > 0
    has_lower = features_dict['lower'] > 0
    has_digits = features_dict['digits'] > 0
    has_symbols = features_dict['symbols'] > 0
    diversity = features_dict['diversity']

    breached_words = _find_breached_substrings(password)
    if breached_words:
        suggestions.append(f"❌ Avoid common words/names. Found: '{breached_words[0]}'")
        mutation_menu.append(_mutate_l33t)
    
    if features_dict['patterns'] > 1.0:
        suggestions.append("❌ Avoid common sequences (like '1234' or 'asdf') and repeats ('aaa').")
        mutation_menu.append(_mutate_insert_symbol)
    
    if diversity < 4:
        suggestions.append("💡 Increase character diversity (use all 4 types).")
        if not has_digits: 
            suggestions.append("   - Add at least one number.")
            mutation_menu.append(_mutate_insert_number)
        if not has_symbols: 
            suggestions.append("   - Add at least one symbol (e.g., !@#$).")
            mutation_menu.append(_mutate_insert_symbol)
        if not has_upper or not has_lower:
            suggestions.append("   - Add a mix of UPPERCASE and lowercase letters.")
            mutation_menu.append(_mutate_toggle_case)
            
    if features_dict['length'] < 12:
        suggestions.append(f"💡 Make it longer. Aim for 12-16+ characters (currently {int(features_dict['length'])}).")
        mutation_menu.append(_mutate_add_suffix)
    
    # --- 3. Check for "Strong" but "Perfect" passwords ---
    # This is the fix for your screenshot.
    # If the verdict was "🟢 Strong" but there are NO suggestions,
    # it's a good password. We can stop here.
    if not suggestions:
        return "✅ This is a very strong password. No immediate suggestions.", []

    # --- 4. If we are here, the password has KNOWN WEAKNESSES ---
    
    suggestions_text = "\n".join(suggestions)
    
    # Failsafe: if no specific rules, just add general fixes
    if not mutation_menu:
        mutation_menu = [_mutate_insert_symbol, _mutate_insert_number, _mutate_toggle_case, _mutate_add_suffix]

    
    final_variants = set()
    attempts = 0
    full_history = [password] + old_passwords_list

    # "keep generating until generating something that is not that similar"
    while len(final_variants) < 3 and attempts < 50:
        new_variant = password
        # Apply 2-3 of the *specific fixes* we found
        mutations_to_apply = random.randint(2, 3)
            
        current_mutation_menu = list(mutation_menu)
        for _ in range(mutations_to_apply):
            if not current_mutation_menu:
                new_variant = _mutate_add_suffix(new_variant)
                continue
                
            gen_func = random.choice(current_mutation_menu)
            new_variant = gen_func(new_variant)
            # We don't remove from the menu, to allow stacking (e.g., add 2 symbols)
            
        # Check if this variant is unique AND not similar to history
        if new_variant not in final_variants and \
           not _is_too_similar(new_variant, full_history, scaler):
            final_variants.add(new_variant)
            
        attempts += 1
    
    # Failsafe: if all our *smart* variants failed, add a random passphrase
    if len(final_variants) == 0:
        passphrase = "-".join(random.sample(WORD_LIST, 3))
        passphrase += random.choice(NUMBERS) + random.choice(SYMBOLS)
        final_variants.add(passphrase)

    return suggestions_text, list(final_variants)