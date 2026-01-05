# utils/heatmap.py (v17 - "Smarter" Non-Aggressive & Syntax Fix)
import numpy as np
import sys
import os
import re
from colorama import Fore, Back, Style, init

# Call init() for Windows compatibility and to auto-reset colors
init(autoreset=True)

# --- Add project root to Python path ---
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from utils.breach_checker import breached_password_set
except ImportError:
    print("Warning: breached_password_set not found. Heatmap will not detect common words.")
    breached_password_set = set() # Failsafe

# --- Define our Terminal Color Map ---
COLOR_MAP = {
    0: Back.RED + Fore.WHITE,
    1: Back.YELLOW + Fore.BLACK,
    2: Back.LIGHTGREEN_EX + Fore.BLACK,
    3: Back.GREEN + Fore.WHITE
}

# --- Smarter Rules ---
def _is_sequential(c1, c2, c3):
    """Checks for simple sequences like 'abc' or '321'."""
    c1, c2, c3 = str(c1), str(c2), str(c3)
    if not (c1.isalnum() and c2.isalnum() and c3.isalnum()):
        return False
    try:
        o1, o2, o3 = ord(c1), ord(c2), ord(c3)
        return (o2 == o1 + 1 and o3 == o2 + 1) or (o2 == o1 - 1 and o3 == o2 - 1)
    except TypeError:
        return False

def _is_repeat(c1, c2, c3):
    """Checks for repeats like 'aaa' or '777'."""
    return c1 == c2 == c3

def _is_common_year(s):
    """Checks for '19XX' or '20XX'."""
    return (s.startswith('19') or s.startswith('20')) and s.isdigit() and len(s) == 4
# --- End of Rules ---


def show_password_heatmap(password):
    """
    Generates and *prints* a terminal-based heatmap of the password's
    character-by-character strength.
    """
    if not password:
        print("Cannot generate heatmap for an empty password.")
        return
        
    n = len(password)
    # Score guide:
    # 0 = Red (Weak: Pattern/Common Word)
    # 1 = Yellow (Neutral: Lowercase)
    # 2 = Green (Good: Uppercase/Digit)
    # 3 = Dark Green (Great: Symbol)
    scores = np.ones(n) # Default to 1 (Yellow)
    chars = list(password)

    # 1. Score by character type (This runs FIRST)
    for i, char in enumerate(chars):
        if char.isdigit():
            scores[i] = 2 # Green
        elif char.isupper():
            scores[i] = 2 # Green
        elif not char.isalnum():
            scores[i] = 3 # Dark Green (Symbol)
        # else: stays 1 (lowercase)

    # 2. Penalize for patterns (This runs SECOND)
    i = 0
    while i < n - 2:
        if _is_sequential(chars[i], chars[i+1], chars[i+2]) or \
           _is_repeat(chars[i], chars[i+1], chars[i+2]):
            scores[i:i+3] = 0 # Red
            i += 3 # Skip the section we just flagged
        else:
            i += 1
            
    # --- !! NEW "SMART" DICTIONARY CHECK !! ---
    # 3. Penalize for common words/years (This runs LAST)
    # This logic now finds the *longest* match first and skips
    # any sub-matches (e.g., it flags "sunshine" not "sun" and "shine")
    i = 0
    while i < n:
        best_match_len = 0
        # Start checking for the longest possible word (12 chars)
        for length in range(12, 3, -1): # 12 down to 4
            if i + length > n:
                continue # Substring is too long to fit
                
            substring = password[i:i+length]
            
            # Check for common year or breached word
            if _is_common_year(substring) or substring.lower() in breached_password_set:
                best_match_len = length
                break # Found the longest possible match starting at 'i'
        
        if best_match_len > 0:
            scores[i : i + best_match_len] = 0 # Color the whole block Red
            i += best_match_len # !! This is the key: we skip ahead !!
        else:
            i += 1
    # --- End of New Logic ---

    # 4. Generate the heatmap string
    heatmap_string = ""
    for i, char in enumerate(chars):
        score = int(scores[i])
        color = COLOR_MAP.get(score, Back.WHITE + Fore.BLACK)
        heatmap_string += color + f" {char} "
    
    print(heatmap_string)
    
# --- !! THE EXTRA "}" SYNTAX ERROR IS NOW GONE !! ---