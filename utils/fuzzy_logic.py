# utils/fuzzy_logic.py
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# --- 1. Define Fuzzy Variables (Antecedents) ---

# We need a numeric range for each input.
# Length: 0 to 40 characters (anything > 40 is just 'long')
# Entropy: 0 to 6 (common range for password entropy)
universe_len = np.arange(0, 41, 1)
universe_ent = np.arange(0, 6.1, 0.1) # Use 6.1 to include 6.0

# --- !! CRITICAL FIX: UNIVERSE FIX !! ---
# np.arange(1, 5, 1) creates [1, 2, 3]. It EXCLUDES 5.
# The diversity score can be 4, which was outside the universe.
# The correct universe that includes [1, 2, 3, 4] is np.arange(1, 6, 1)
# which creates [1, 2, 3, 4, 5] (and 5 is fine to have).
universe_div = np.arange(1, 6, 1) 
# --- End of Fix ---

# Output variable: Strength score from 0 to 10
universe_str = np.arange(0, 10.1, 0.1) # Use 10.1 to include 10.0

# Create the fuzzy input variables
length = ctrl.Antecedent(universe_len, 'length')
entropy = ctrl.Antecedent(universe_ent, 'entropy')
diversity = ctrl.Antecedent(universe_div, 'diversity')

# Create the fuzzy output variable (Consequent)
strength = ctrl.Consequent(universe_str, 'strength')

# --- 2. Define Fuzzy Membership Functions (Sets) ---
# These define what "Short", "Medium", "High", etc., mean.

# Length: {Short, Medium, Long}
length['Short'] = fuzz.trapmf(universe_len, [0, 0, 6, 9])      # 0-9
length['Medium'] = fuzz.trapmf(universe_len, [7, 10, 14, 17]) # 7-17
length['Long'] = fuzz.trapmf(universe_len, [15, 20, 40, 40])  # 15+

# Entropy: {Low, Medium, High}
entropy['Low'] = fuzz.trapmf(universe_ent, [0, 0, 2.0, 2.7])   # 0-2.7
entropy['Medium'] = fuzz.trapmf(universe_ent, [2.5, 3.0, 3.5, 4.0]) # 2.5-4.0
entropy['High'] = fuzz.trapmf(universe_ent, [3.8, 4.2, 6, 6])   # 3.8+

# Diversity: {Poor, Moderate, Rich}
# (1 = one set, 2 = two sets, 3 = three sets, 4 = all four)
# This logic is now valid because our universe is [1, 2, 3, 4, 5]
diversity['Poor'] = fuzz.trapmf(universe_div, [1, 1, 1, 2])     # 1
diversity['Moderate'] = fuzz.trapmf(universe_div, [1, 2, 2, 3]) # 2
diversity['Rich'] = fuzz.trapmf(universe_div, [2, 3, 4, 4])     # 3 or 4

# Output Strength: {Very Weak, Weak, Medium, Strong, Very Strong}
strength['Very Weak'] = fuzz.trapmf(universe_str, [0, 0, 1, 2.5])
strength['Weak'] = fuzz.trapmf(universe_str, [1.5, 2.5, 3.5, 4.5])
strength['Medium'] = fuzz.trapmf(universe_str, [3.5, 4.5, 5.5, 6.5])
strength['Strong'] = fuzz.trapmf(universe_str, [5.5, 6.5, 7.5, 8.5])
strength['Very Strong'] = fuzz.trapmf(universe_str, [7.5, 8.5, 10, 10])

# --- 3. Define the Fuzzy Rules (The "Expert") ---
rule1 = ctrl.Rule(entropy['High'] & length['Long'], strength['Strong'])
rule2 = ctrl.Rule(entropy['Medium'] & diversity['Poor'], strength['Weak'])
rule3 = ctrl.Rule(length['Short'] | diversity['Poor'], strength['Very Weak'])
rule4 = ctrl.Rule(entropy['Low'] | length['Short'], strength['Very Weak'])
rule5 = ctrl.Rule(entropy['Low'] & length['Medium'] & diversity['Moderate'], strength['Weak'])
rule6 = ctrl.Rule(entropy['Medium'] & length['Medium'] & diversity['Moderate'], strength['Medium'])
rule7 = ctrl.Rule(entropy['High'] & length['Medium'] & diversity['Rich'], strength['Strong'])
rule8 = ctrl.Rule(entropy['High'] & length['Long'] & diversity['Rich'], strength['Very Strong'])
# Add a default 'catch-all' rule for moderate cases not covered
rule9 = ctrl.Rule(entropy['Medium'] & length['Medium'] & diversity['Rich'], strength['Medium'])
rule10 = ctrl.Rule(entropy['Medium'] & length['Long'] & diversity['Rich'], strength['Strong'])

# --- 4. Build the Control System ---
password_strength_ctrl = ctrl.ControlSystem([
    rule1, rule2, rule3, rule4, rule5, rule6, rule7, rule8, rule9,rule10
])
# Create a simulation object
password_simulation = ctrl.ControlSystemSimulation(password_strength_ctrl)


def calculate_fuzzy_strength(features_dict):
    """
    Calculates the fuzzy strength score based on password features.
    
    Args:
        features_dict (dict): A dictionary of the 7 features.
        
    Returns:
        float: A strength score from 0 to 10.
    """
    
    # --- A. Calculate the 'Diversity' Input ---
    div_score = (
        (features_dict['upper'] > 0) +
        (features_dict['lower'] > 0) +
        (features_dict['digits'] > 0) +
        (features_dict['symbols'] > 0)
    )
    # Ensure diversity is at least 1 (for the fuzzy input range)
    if div_score == 0:
        div_score = 1
        
    # --- B. Pass Crisp Inputs to the Simulation ---
    try:
        password_simulation.input['length'] = features_dict['length']
        password_simulation.input['entropy'] = features_dict['entropy']
        password_simulation.input['diversity'] = div_score
    except Exception as e:
        # This can happen if a value is wildly out of range
        print(f"Warning: Error setting fuzzy inputs: {e}")
        return 0 # Default to 0

    # --- C. Run the Simulation ---
    try:
        password_simulation.compute()
    except:
        # Catch any internal skfuzzy compute errors
        print("Warning: Fuzzy simulation compute failed. Defaulting score.")
        return 1.0 # Default to a 'Very Weak' score

    # --- D. Return the Defuzzified Output Score (SAFETY NET) ---
    # This check prevents the KeyError. If no rules fired,
    # we default to a low score.
    if 'strength' not in password_simulation.output:
        # This happens if no rules were activated
        print("Warning: No fuzzy rules were activated. Defaulting score.")
        return 1.5 # Default to 'Very Weak'
        
    return password_simulation.output['strength']