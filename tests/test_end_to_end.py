#!/usr/bin/env python3
"""
End-to-end test of the complete override button fix
"""

import asyncio
import sys
import os
import json

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

async def test_end_to_end_override():
    """Test the complete override flow end-to-end"""
    
    print("End-to-End Override Button Test")
    print("=" * 50)
    
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.models import Base, User, ChatSession
        from app.services import SessionService, CalendarService
        from app.telegram.handlers import handle_create_event, handle_conflict_resolution
        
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
        
        # Create services
        session_service = SessionService(db)
        
        # Mock calendar service with conflicts
        class MockCalendarServiceWithConflicts:
            def create_event(self, **kwargs):
                # Simulate conflict
                return {
                    'success': False,
                    'type': 'conflict',
                    'conflicts': [
                        {
                            'title': 'Sales progress',
                            'start': '2025-08-05T18:00:00+04:00',
                            'end': '2025-08-05T20:00:00+04:00',
                            'location': 'Google Meet',
                            'attendees': ['ashajk2001@yahoo.com', 'jayappan@yahoo.com']
                        }
                    ],
                    'proposed_event': {
                        'title': kwargs['title'],
                        'start_time': kwargs['start_time'].isoformat(),
                        'end_time': kwargs['end_time'].isoformat(),
                        'attendees': kwargs.get('attendees', []),
                        'description': kwargs.get('description'),
                        'location': kwargs.get('location')
                    }
                }
            
            def create_event_force(self, **kwargs):
                # Simulate successful forced creation
                return {
                    'success': True,
                    'message': 'Event created successfully',
                    'event_url': 'https://calendar.google.com/event/123'
                }
        
        calendar_service = MockCalendarServiceWithConflicts()
        
        # Get or create session
        chat_session = session_service.get_or_create_session(test_user, 67890)
        
        print(f"1. Created session: {chat_session.session_id}")
        
        # Simulate initial event creation request
        from datetime import datetime
        import pytz
        
        gst_tz = pytz.timezone('Asia/Dubai')
        start_time = gst_tz.localize(datetime(2025, 8, 5, 19, 0))  # 7 PM
        end_time = gst_tz.localize(datetime(2025, 8, 5, 21, 0))    # 9 PM
        
        intent_result = {
            'intent': 'create_event',
            'entities': {
                'title': 'CEO meeting',
                'date': '2025-08-05',
                'start_time': '19:00',
                'end_time': '21:00',
                'attendees': ['jayappan@gmail.com']
            },
            'force_create': False
        }
        
        print("2. Attempting to create event (will trigger conflict)...")
        
        # This should detect conflict and store conflict data
        result = await handle_create_event(
            calendar_service, test_user, intent_result, None, session_service, chat_session
        )
        
        print(f"3. Result: {result['success']} - {result.get('type')}")
        
        if result.get('type') == 'conflict_options':
            print("✅ Conflict detected and stored")
            
            # Verify conflict data is stored
            stored_data = session_service.get_conflict_data(chat_session)
            if stored_data:
                print(f"✅ Conflict data stored: {stored_data['proposed_event']['title']}")
            else:
                print("❌ Conflict data not stored")
                return False
        else:
            print("❌ Conflict not detected as expected")
            return False
        
        # Simulate button click - get fresh session like real request would
        print("\n4. Simulating user clicking 'Override' button...")
        fresh_session = session_service.get_or_create_session(test_user, 67890)
        
        # Handle override action
        override_result = await handle_conflict_resolution(
            'override', [], calendar_service, test_user, session_service, fresh_session
        )
        
        print(f"5. Override result: {override_result}")
        
        if override_result and override_result.get('success'):
            print("✅ Override successful!")
            print(f"✅ Message: {override_result['message']}")
            
            # Verify conflict data was cleared
            remaining_data = session_service.get_conflict_data(fresh_session)
            if not remaining_data:
                print("✅ Conflict data cleared after override")
                return True
            else:
                print("❌ Conflict data not cleared")
                return False
        else:
            print("❌ Override failed")
            return False
            
        db.close()
        
    except Exception as e:
        print(f"\n❌ ERROR during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    success = await test_end_to_end_override()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 END-TO-END OVERRIDE FIX: WORKING PERFECTLY!")
        print("\nComplete flow verified:")
        print("1. ✅ Initial event creation detects conflicts")
        print("2. ✅ Conflict data is stored persistently")
        print("3. ✅ Button click retrieves stored data")
        print("4. ✅ Override creates event immediately")
        print("5. ✅ Conflict data is cleaned up")
        print("\n🚀 Ready for production!")
    else:
        print("❌ END-TO-END TEST: FAILED")

if __name__ == "__main__":
    asyncio.run(main())
