#!/usr/bin/env python3
"""
Migration script to add session_data column to existing database
"""

import sqlite3
import os
import sys

def migrate_database():
    """Add session_data column to chat_sessions table"""
    
    db_path = "scheduler.db"
    
    if not os.path.exists(db_path):
        print(f"Database file {db_path} not found. No migration needed.")
        return True
    
    try:
        # Connect to the database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if the column already exists
        print("Checking current table structure...")
        cursor.execute("PRAGMA table_info(chat_sessions)")
        columns = [column[1] for column in cursor.fetchall()]
        print(f"Current columns: {columns}")
        
        if 'session_data' in columns:
            print("✅ session_data column already exists. No migration needed.")
            conn.close()
            return True
        
        print("Adding session_data column to chat_sessions table...")
        
        # Add the new column
        cursor.execute("ALTER TABLE chat_sessions ADD COLUMN session_data TEXT")
        
        # Commit the changes
        conn.commit()
        
        # Verify the column was added
        cursor.execute("PRAGMA table_info(chat_sessions)")
        new_columns = [column[1] for column in cursor.fetchall()]
        print(f"New columns: {new_columns}")
        
        conn.close()
        
        print("✅ Database migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        success = migrate_database()
        if success:
            print("\n🎉 Database is ready!")
        else:
            print("\n❌ Migration failed!")
            sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
