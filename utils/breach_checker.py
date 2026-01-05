# utils/breach_checker.py (v3 - Quiet)
import os

breached_password_set = set()

def load_breach_list():
    """
    Loads the breached passwords from data/breached_passwords.txt
    into the global breached_password_set.
    """
    global breached_password_set
    
    if breached_password_set:
        return True # Already loaded

    # --- THIS IS THE QUIET PART ---
    # We will no longer print "Loading..."
    
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    file_path = os.path.join(project_root, 'data', 'breached_passwords.txt')

    if not os.path.exists(file_path):
        print(f"⚠️ WARNING: Breach file not found at {file_path}. Breach checking disabled.")
        return False
        
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                breached_password_set.add(line.strip())
        
        # We will only print this *once* if the script is run directly
        if __name__ == "__main__":
             print(f"✅ Breach intelligence loaded. {len(breached_password_set):,} passwords on file.")
        return True
    except Exception as e:
        print(f"❌ ERROR: Failed to load breach file. {e}")
        return False

def check_if_breached(password):
    """
    Checks if a given password is in the loaded breach list.
    """
    global breached_password_set
    return password in breached_password_set

# Add this to test the file directly
if __name__ == "__main__":
    load_breach_list()