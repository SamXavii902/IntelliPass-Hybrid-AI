# main.py (v5 - With Feature Engineering)
import sys, os
import pandas as pd
import time
import math

# --- Add project root to Python path ---
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# --- Local Imports ---
from utils.feature_extraction import extract_features_batch

# --- Configuration ---
INPUT_FILE = "data/password_dataset.csv"
OUTPUT_FILE = "outputs/extracted_features.csv"
CHUNK_SIZE = 100000  # Process 100,000 passwords at a time

def _count_total_rows(filepath):
    """Helper function to quickly count rows in a large file."""
    print("Counting total passwords... (this may take a moment)")
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            total = sum(1 for row in f) - 1  # Subtract 1 for the header
        return total
    except Exception as e:
        print(f"Error counting file: {e}. Assuming 10,000,000 rows.")
        return 10000000

def calculate_diversity(features_df):
    """
    Calculates the 'diversity' score (1-4) based on feature ratios.
    This is our new engineered feature.
    """
    # Check if each character set is present (ratio > 0)
    has_upper = (features_df['upper'] > 0).astype(int)
    has_lower = (features_df['lower'] > 0).astype(int)
    has_digits = (features_df['digits'] > 0).astype(int)
    has_symbols = (features_df['symbols'] > 0).astype(int)
    
    # Sum them up to get a score from 1 to 4
    diversity_score = has_upper + has_lower + has_digits + has_symbols
    
    # Handle the (rare) case of a password with no features (e.g., empty string)
    diversity_score[diversity_score == 0] = 1
    return diversity_score

def main():
    """
    Main function to run the batch-processing feature extraction.
    Now includes 'diversity' and excludes 'breached'.
    """
    print("🔹 IntelliPass – Phase 2: Batch Feature Extraction (v5) 🔹\n")
    
    # --- CRITICAL: Delete the old feature file ---
    if os.path.exists(OUTPUT_FILE):
        print(f"Deleting old feature file: {OUTPUT_FILE}")
        os.remove(OUTPUT_FILE)
        print("Old file deleted.\n")
    
    if not os.path.exists(INPUT_FILE):
        print(f"❌ ERROR: Input file not found at {INPUT_FILE}")
        return

    # --- 1. Setup ---
    total_passwords = _count_total_rows(INPUT_FILE)
    if total_passwords <= 0:
        print("❌ ERROR: Input file is empty.")
        return
        
    total_chunks = math.ceil(total_passwords / CHUNK_SIZE)
    start_time = time.time()
    
    os.makedirs('outputs', exist_ok=True)
    
    # --- 'breached_list' has been REMOVED. ---

    is_header_written = False

    # --- 2. Process File in Chunks ---
    print(f"Starting feature extraction for {total_passwords:,} passwords.")
    print(f"Total chunks: {total_chunks} (at {CHUNK_SIZE:,} rows per chunk)\n")

    try:
        reader = pd.read_csv(INPUT_FILE, chunksize=CHUNK_SIZE)
        
        for i, chunk in enumerate(reader):
            chunk_start_time = time.time()
            chunk_num = i + 1
            
            print(f"--- Processing Chunk {chunk_num} / {total_chunks} ---")
            
            passwords = chunk['password'].astype(str)
            
            # --- 3. Extract Features ---
            print(f"Extracting features for {len(passwords)} passwords...")
            features_list = extract_features_batch(passwords.tolist())
            
            feature_cols = [
                "length", "upper", "lower", "digits", "symbols", 
                "entropy", "patterns"
            ]
            
            feature_df = pd.DataFrame(features_list, columns=feature_cols)
            
            # --- !! NEW FEATURE ENGINEERING !! ---
            # Add the new 'diversity' feature
            feature_df['diversity'] = calculate_diversity(feature_df)
            
            # Add the label
            feature_df['label'] = chunk['label'].values
            
            # --- 'breached' calculation has been REMOVED. ---

            # --- 4. Save Chunk to CSV ---
            feature_df.to_csv(
                OUTPUT_FILE, 
                mode='a', 
                header=not is_header_written, 
                index=False
            )
            
            is_header_written = True 

            # --- 5. Report Progress ---
            elapsed_total = time.time() - start_time
            chunks_done = chunk_num
            avg_time_per_chunk = elapsed_total / chunks_done
            chunks_remaining = total_chunks - chunks_done
            eta_seconds = chunks_remaining * avg_time_per_chunk
            
            print(f"Chunk saved. (Took {time.time() - chunk_start_time:.2f}s)")
            
            if eta_seconds > 60:
                print(f"Estimated time remaining: {eta_seconds / 60:.2f} minutes.\n")
            else:
                print(f"Estimated time remaining: {eta_seconds:.2f} seconds.\n")

    except Exception as e:
        print(f"\n--- ❌ AN ERROR OCCURRED ---")
        print(f"Error during processing: {e}")
        return

    print("--- ✅ All Chunks Processed ---")
    print(f"Feature extraction complete.")
    print(f"Your feature file is ready at: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()