# utils/feature_extraction.py
import math
import string
import numpy as np

def char_type_ratios(password: str):
    if not password:
        return 0, 0, 0, 0
    total = len(password)
    upper = sum(1 for c in password if c.isupper()) / total
    lower = sum(1 for c in password if c.islower()) / total
    digits = sum(1 for c in password if c.isdigit()) / total
    symbols = sum(1 for c in password if c in string.punctuation) / total
    return upper, lower, digits, symbols


def shannon_entropy(password: str):
    if not password:
        return 0
    probs = [password.count(ch) / len(password) for ch in set(password)]
    return round(-sum(p * math.log2(p) for p in probs), 3)


def detect_simple_patterns(password: str):
    """Detect simple repeating or sequential patterns."""
    if not password:
        return 0
    seq_count = 0
    for i in range(len(password) - 2):
        chunk = password[i:i+3]
        if all(ord(chunk[j+1]) - ord(chunk[j]) == 1 for j in range(2 - 1)):
            seq_count += 1
    repeats = sum(1 for i in range(len(password)-1) if password[i] == password[i+1])
    return seq_count + repeats


def extract_features(password: str):
    """Return numeric feature vector for a single password."""
    length = len(password)
    upper, lower, digits, symbols = char_type_ratios(password)
    entropy = shannon_entropy(password)
    pattern_score = detect_simple_patterns(password)

    return np.array([length, upper, lower, digits, symbols, entropy, pattern_score], dtype=float)


def extract_features_batch(passwords):
    """Return feature vectors for a list of passwords."""
    return np.vstack([extract_features(pw) for pw in passwords])
