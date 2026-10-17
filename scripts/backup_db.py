"""
StockGuard AI - Safe Database Backup Script
Creates timestamped backups of stockguard.db or dumps PostgreSQL data.
"""

import os
import shutil
import sqlite3
from datetime import datetime

def backup_sqlite():
    source = os.getenv("DATABASE_PATH", "stockguard.db")
    if not os.path.exists(source):
        print(f"[!] Source database '{source}' does not exist.")
        return

    backup_dir = "backups"
    os.makedirs(backup_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(backup_dir, f"stockguard_backup_{timestamp}.db")

    # Use SQLite online backup API to ensure clean snapshot even during active writes
    src_conn = sqlite3.connect(source)
    dst_conn = sqlite3.connect(dest)
    with dst_conn:
        src_conn.backup(dst_conn)
    dst_conn.close()
    src_conn.close()

    print(f"[+] Safe database backup created successfully: {dest}")

if __name__ == "__main__":
    backup_sqlite()
