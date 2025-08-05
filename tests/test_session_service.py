#!/usr/bin/env python3
"""
Quick test to verify the session service works with the new column
"""

import sys
import os

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

def test_session_service():
    """Test that the session service works with the new session_data column"""
    
    try:
        from app.database import get_db
        from app.services import UserService, SessionService
        
        # Get database session
        db_gen = get_db()
        db = next(db_gen)
        
        try:
            # Create test user service
            user_service = UserService(db)
            
            # Get or create a test user
            test_user = user_service.get_or_create_user(
                telegram_id=99999,
                username="testuser",
                first_name="Test",
                last_name="User"
            )
            
            print(f"✅ Created/retrieved user: {test_user.first_name}")
            
            # Create session service
            session_service = SessionService(db)
            
            # Get or create session
            session = session_service.get_or_create_session(test_user, 12345)
            
            print(f"✅ Created/retrieved session: {session.session_id}")
            
            # Test storing conflict data
            test_conflict_data = {
                'proposed_event': {
                    'title': 'Test Meeting',
                    'start_time': '2025-08-05T19:00:00+04:00',
                    'end_time': '2025-08-05T21:00:00+04:00',
                    'attendees': ['test@example.com']
                }
            }
            
            session_service.store_conflict_data(session, test_conflict_data)
            print("✅ Stored conflict data successfully")
            
            # Test retrieving conflict data
            retrieved_data = session_service.get_conflict_data(session)
            
            if retrieved_data and retrieved_data['proposed_event']['title'] == 'Test Meeting':
                print("✅ Retrieved conflict data successfully")
                
                # Test clearing conflict data
                session_service.clear_conflict_data(session)
                
                # Verify it's cleared
                cleared_data = session_service.get_conflict_data(session)
                if not cleared_data:
                    print("✅ Cleared conflict data successfully")
                    return True
                else:
                    print("❌ Failed to clear conflict data")
                    return False
            else:
                print("❌ Failed to retrieve conflict data")
                return False
                
        finally:
            db.close()
            
    except Exception as e:
        print(f"❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Testing Session Service with new session_data column")
    print("=" * 55)
    
    success = test_session_service()
    
    print("\n" + "=" * 55)
    if success:
        print("🎉 SESSION SERVICE: WORKING PERFECTLY!")
        print("✅ Database migration successful")
        print("✅ Conflict data storage working")
        print("✅ Ready for override button fix!")
    else:
        print("❌ SESSION SERVICE: STILL HAS ISSUES")
