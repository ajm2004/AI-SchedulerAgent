#!/usr/bin/env python3
"""
Test script to verify conflict data persistence works correctly
"""

import asyncio
import sys
import os

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

async def test_conflict_data_persistence():
    """Test that conflict data persists between requests"""
    
    print("Testing Conflict Data Persistence")
    print("=" * 50)
    
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.models import Base, User, ChatSession
        from app.services import SessionService
        
        # Create in-memory database for testing
        engine = create_engine("sqlite:///:memory:", echo=False)
        Base.metadata.create_all(bind=engine)
        TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        db = TestSessionLocal()
        
        # Create test user
        test_user = User(
            telegram_id=12345,
            username="testuser", 
            first_name="Test",
            last_name="User"
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)
        
        # Create session service
        session_service = SessionService(db)
        
        # Get or create session
        chat_session = session_service.get_or_create_session(test_user, 67890)
        
        print(f"Created session: {chat_session.session_id}")
        
        # Store conflict data
        conflict_data = {
            'proposed_event': {
                'title': 'CEO meeting',
                'start_time': '2025-08-05T19:00:00+04:00',
                'end_time': '2025-08-05T21:00:00+04:00',
                'attendees': ['jayappan@gmail.com'],
                'description': None,
                'location': None
            },
            'conflicts': [
                {
                    'title': 'Sales progress',
                    'start': '2025-08-05T18:00:00+04:00',
                    'end': '2025-08-05T20:00:00+04:00'
                }
            ]
        }
        
        print("Storing conflict data...")
        session_service.store_conflict_data(chat_session, conflict_data)
        
        # Verify data is stored
        stored_data = session_service.get_conflict_data(chat_session)
        if stored_data:
            print("✅ Conflict data stored successfully")
            print(f"Stored event: {stored_data['proposed_event']['title']}")
        else:
            print("❌ Failed to store conflict data")
            return False
        
        # Simulate new request by getting the session again (fresh object)
        print("\nSimulating new request (getting fresh session object)...")
        fresh_session = session_service.get_or_create_session(test_user, 67890)
        
        # Try to retrieve conflict data from fresh session
        retrieved_data = session_service.get_conflict_data(fresh_session)
        
        if retrieved_data:
            print("✅ Conflict data persisted across requests!")
            print(f"Retrieved event: {retrieved_data['proposed_event']['title']}")
            print(f"Retrieved attendees: {retrieved_data['proposed_event']['attendees']}")
            
            # Test the override functionality
            from app.telegram.handlers import handle_conflict_resolution
            
            # Mock calendar service
            class MockCalendarService:
                def create_event_force(self, **kwargs):
                    print(f"✅ create_event_force called with: {kwargs['title']}")
                    return {
                        'success': True,
                        'message': 'Event created successfully',
                        'event_url': 'https://calendar.google.com/event/123'
                    }
            
            calendar_service = MockCalendarService()
            
            # Test override with persistent data
            print("\nTesting override with persistent conflict data...")
            result = await handle_conflict_resolution(
                'override', [], calendar_service, test_user, session_service, fresh_session
            )
            
            if result and result.get('success'):
                print("✅ Override worked with persistent data!")
                print(f"Message: {result['message']}")
                
                # Verify conflict data was cleared
                remaining_data = session_service.get_conflict_data(fresh_session)
                if not remaining_data:
                    print("✅ Conflict data cleared after override")
                    return True
                else:
                    print("❌ Conflict data not cleared after override")
                    return False
            else:
                print("❌ Override failed with persistent data")
                print(f"Result: {result}")
                return False
            
        else:
            print("❌ Conflict data did not persist across requests")
            return False
            
        db.close()
        
    except Exception as e:
        print(f"\n❌ ERROR during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    success = await test_conflict_data_persistence()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ CONFLICT DATA PERSISTENCE: WORKING CORRECTLY")
        print("\nThe fix ensures:")
        print("1. ✅ Conflict data is stored in database")
        print("2. ✅ Data persists between button clicks")
        print("3. ✅ Override works with persistent data")
        print("4. ✅ Data is cleared after successful override")
    else:
        print("❌ CONFLICT DATA PERSISTENCE: STILL HAS ISSUES")

if __name__ == "__main__":
    asyncio.run(main())
