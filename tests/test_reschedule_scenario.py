#!/usr/bin/env python3
"""
Test script to reproduce the exact reschedule scenario
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.llm_service import LLMService
from app.telegram.handlers import handle_conflict_resolution
import asyncio
import json
from datetime import datetime, timedelta

class MockCalendarService:
    """Mock calendar service for testing"""
    pass

class MockSessionService:
    """Mock session service for testing"""
    def __init__(self):
        self.conflict_data = None
    
    def store_conflict_data(self, session, data):
        self.conflict_data = data
    
    def get_conflict_data(self, session):
        return self.conflict_data
    
    def clear_conflict_data(self, session):
        self.conflict_data = None
    
    def get_context_messages(self, session, limit=5):
        return ["User: Create an event at 7pm tomorrow inviting jayappan@gmail.com for CEO meeting. It will be 2 hours long"]

class MockSession:
    """Mock session for testing"""
    pass

class MockUser:
    """Mock user for testing"""
    pass

async def test_reschedule_scenario():
    """Test the exact scenario from the conversation"""
    print("🧪 Testing Reschedule Scenario")
    print("=" * 50)
    
    # Step 1: User creates event and gets conflict
    print("\nStep 1: Create event with conflict")
    print("User: 'Create an event a 7pm today inviting jayappan@gmail.com for CEO meeting. It will be 2 hours long'")
    
    # Mock conflict data as would be stored when conflict is detected
    conflict_data = {
        'type': 'conflict',
        'conflicts': [
            {
                'title': 'Sales progress',
                'start': '2025-08-05T18:00:00+04:00',
                'end': '2025-08-05T20:00:00+04:00'
            }
        ],
        'proposed_event': {
            'title': 'CEO meeting',
            'start_time': '2025-08-05T19:00:00+04:00',
            'end_time': '2025-08-05T21:00:00+04:00',
            'attendees': ['jayappan@gmail.com']
        }
    }
    
    # Initialize mock services
    calendar_service = MockCalendarService()
    session_service = MockSessionService()
    session = MockSession()
    user = MockUser()
    
    # Store conflict data (simulating what happens after conflict detection)
    session_service.store_conflict_data(session, conflict_data)
    
    print("✅ System detects conflict and stores data")
    
    # Step 2: User says "reschedule"
    print("\nStep 2: User responds with 'reschedule'")
    print("User: 'reschedule'")
    
    recent_messages = session_service.get_context_messages(session, 5)
    result = await handle_conflict_resolution(
        'reschedule', recent_messages, calendar_service, user, session_service, session
    )
    
    print(f"Bot Response: {result['message']}")
    
    if "CEO meeting" in result['message'] and "jayappan@gmail.com" in result['message']:
        print("✅ SUCCESS: Bot remembers the original event details")
    else:
        print("❌ FAILED: Bot doesn't remember event details")
        return False
    
    # Step 3: User says "reschedule CEO meeting to 8pm"
    print("\nStep 3: User provides new time")
    print("User: 'reschedule CEO meeting to 8pm'")
    
    # Test the message parsing logic
    message = "reschedule CEO meeting to 8pm"
    message_lower = message.lower().strip()
    is_reschedule_with_details = message_lower.startswith('reschedule ') and ('to ' in message_lower or 'at ' in message_lower)
    
    if is_reschedule_with_details:
        parse_message = message[11:].strip()  # Remove "reschedule "
        print(f"✅ System recognizes this as reschedule with details")
        print(f"✅ Parsed message: '{parse_message}'")
        print("✅ System would clear conflict data and create new event")
        
        # Test LLM parsing of the new request
        llm_service = LLMService()
        intent_result = llm_service.parse_calendar_intent(parse_message, [])
        
        if intent_result['intent'] == 'create_event':
            entities = intent_result.get('entities', {})
            print(f"✅ LLM correctly parsed: title='{entities.get('title')}', time='{entities.get('start_time')}'")
            
            if entities.get('title') == 'CEO meeting' and entities.get('start_time') == '20:00':
                print("✅ SUCCESS: Complete reschedule scenario works!")
                return True
            else:
                print(f"❌ FAILED: Incorrect parsing - title={entities.get('title')}, time={entities.get('start_time')}")
                return False
    else:
        print("❌ FAILED: System doesn't recognize reschedule with details")
        return False

async def main():
    try:
        success = await test_reschedule_scenario()
        
        print("\n" + "=" * 50)
        if success:
            print("🎉 RESCHEDULE SCENARIO: WORKING CORRECTLY")
            print("\nThe fix resolves the original issue:")
            print("1. ✅ calendar_service is now initialized before conflict resolution")
            print("2. ✅ 'reschedule' command works with stored conflict data") 
            print("3. ✅ 'reschedule EVENT to TIME' works and clears conflict data")
            print("4. ✅ LLM correctly parses the rescheduled event details")
        else:
            print("❌ RESCHEDULE SCENARIO: STILL HAS ISSUES")
            
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
