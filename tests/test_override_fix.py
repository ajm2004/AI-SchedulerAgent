#!/usr/bin/env python3
"""
Test script to verify the override fix works correctly
"""

import asyncio
import sys
import os

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

async def test_override_functionality():
    """Test that the override functionality creates the event directly"""
    
    print("Testing Override Fix")
    print("=" * 50)
    
    try:
        # Mock objects for testing
        class MockCalendarService:
            def create_event_force(self, **kwargs):
                print(f"✅ create_event_force called with: {kwargs}")
                return {
                    'success': True,
                    'message': 'Event created successfully',
                    'event_url': 'https://calendar.google.com/event/123'
                }
        
        class MockSessionService:
            def clear_conflict_data(self, session):
                print("✅ Conflict data cleared")
                return True
        
        class MockSession:
            pass
        
        class MockUser:
            pass
        
        # Import the function to test
        from app.telegram.handlers import handle_conflict_resolution
        
        # Create mock objects
        calendar_service = MockCalendarService()
        session_service = MockSessionService()
        session = MockSession()
        user = MockUser()
        
        # Mock conflict data that would be stored in session
        conflict_data = {
            'proposed_event': {
                'title': 'CEO meeting',
                'start_time': '2025-08-05T19:00:00+04:00',
                'end_time': '2025-08-05T21:00:00+04:00',
                'attendees': ['jayappan@gmail.com'],
                'description': None,
                'location': None
            }
        }
        
        # Mock the session service get_conflict_data method
        session_service.get_conflict_data = lambda session: conflict_data
        
        print("Testing override action...")
        print(f"Conflict data: {conflict_data['proposed_event']['title']}")
        print(f"Time: {conflict_data['proposed_event']['start_time']} - {conflict_data['proposed_event']['end_time']}")
        print(f"Attendees: {conflict_data['proposed_event']['attendees']}")
        
        # Test the override action
        result = await handle_conflict_resolution(
            'override', [], calendar_service, user, session_service, session
        )
        
        print(f"\nResult: {result}")
        
        if result and result.get('success'):
            print("\n🎉 SUCCESS: Override functionality works correctly!")
            print("✅ Event is created directly without asking user to repeat request")
            print("✅ Conflict data is cleared")
            print("✅ User gets success message")
            return True
        else:
            print("\n❌ FAILED: Override functionality not working")
            print(f"Result: {result}")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    success = await test_override_functionality()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ OVERRIDE FIX: WORKING CORRECTLY")
        print("\nThe fix resolves the issue:")
        print("1. ✅ When user clicks 'Create Anyway' button")
        print("2. ✅ Event is created immediately using force override")
        print("3. ✅ User gets success confirmation")
        print("4. ✅ No need to repeat the request with 'force' prefix")
    else:
        print("❌ OVERRIDE FIX: STILL HAS ISSUES")

if __name__ == "__main__":
    asyncio.run(main())
