"""
StockGuard AI - Secure Local Password Reset Utility
Run this script from the Windows terminal to reset the password for any local user.
Preserves all products, sales records, and inventory data in stockguard.db.
"""

import sys
import argparse
import getpass

# Ensure standard UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import database

def main():
    parser = argparse.ArgumentParser(description="StockGuard AI Local Password Reset Tool")
    parser.add_argument("-u", "--username", help="Username to reset (e.g. admin)")
    parser.add_argument("-p", "--password", help="New password (optional; if omitted, you will be prompted securely)")
    args = parser.parse_args()

    # Ensure database tables exist
    database.init_db()

    # Get list of registered users
    conn = database.get_connection()
    cur = conn.cursor()
    cur.execute("SELECT username, email FROM users ORDER BY id ASC")
    user_rows = cur.fetchall()
    conn.close()
    
    usernames = [r["username"] for r in user_rows]
    emails = [r["email"] for r in user_rows if r["email"]]
    all_identifiers = list(set(usernames + emails))

    if not usernames:
        print("\n[!] No users found in the database. Please start the application using:")
        print("    python -m streamlit run app.py")
        print("    and complete the initial administrator registration wizard.\n")
        sys.exit(1)

    print("\n=======================================================")
    print("      [StockGuard AI] Secure Password Reset Utility     ")
    print("=======================================================")
    print(f"Registered user accounts found: {', '.join(usernames)}")

    target_user = args.username
    if not target_user:
        default_user = "admin" if "admin" in usernames else usernames[0]
        input_user = input(f"\nEnter username or email to reset [{default_user}]: ").strip().lower()
        target_user = input_user if input_user else default_user

    if target_user not in usernames and target_user not in emails:
        print(f"\n[!] Error: Account '{target_user}' does not exist in the database.")
        print(f"    Available users: {', '.join(usernames)}")
        sys.exit(1)

    new_password = args.password
    if not new_password:
        try:
            new_password = getpass.getpass(f"Enter new password for '{target_user}' (min 6 characters): ")
        except Exception:
            new_password = input(f"Enter new password for '{target_user}' (min 6 characters): ")

        if len(new_password) < 6:
            print("\n[!] Error: Password must be at least 6 characters long.")
            sys.exit(1)

        try:
            confirm = getpass.getpass("Confirm new password: ")
        except Exception:
            confirm = input("Confirm new password: ")

        if new_password != confirm:
            print("\n[!] Error: Passwords do not match. Password reset aborted.")
            sys.exit(1)

    # Perform password reset
    ok, msg = database.reset_password(target_user, new_password)
    if ok:
        print("\n-------------------------------------------------------")
        print(f" SUCCESS: {msg}")
        print("-------------------------------------------------------")
        print(" All products, sales history, and inventory data were preserved.")
        print("\n You can now open your browser and log in:")
        print(" URL      : http://localhost:8501")
        print(f" Username : {target_user}")
        print(" Password : [The new password you just set]")
        print("=======================================================\n")
    else:
        print(f"\n[!] Error: {msg}\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
