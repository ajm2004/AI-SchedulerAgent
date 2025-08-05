#!/usr/bin/env python3
"""
Test the LLM parsing for the exact user scenario
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.llm_service import LLMService

def test_user_scenario():
    """Test the exact user messages that were failing"""
    
    print("Testing the exact user scenario...")
    
    # Initialize LLM service
    llm_service = LLMService()
    
    # Test the exact messages from the user
    test_messages = [
        "Update the Sales progress meeting at 6pm tomorrow to include jayappan@yahoo.com (Jayakumar)",
        "Update the event Sales progress at 6pm tomorrow to include jayappan@yahoo.com (Jayakumar)"
    ]
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n--- Test Message {i} ---")
        print(f"Input: {message}")
        
        try:
            result = llm_service.parse_calendar_intent(message)
            print(f"Intent: {result['intent']}")
            print(f"Entities: {result['entities']}")
            print(f"Missing: {result['missing']}")
            print(f"Follow-up: {result['follow_up_question']}")
            
            # Check what the handler would do
            entities = result.get('entities', {})
            
            print(f"\nHandler Analysis:")
            print(f"Title: '{entities.get('title')}'")
            print(f"Event query: '{entities.get('event_query')}'")
            print(f"Date: {entities.get('date')}")
            print(f"Start time: {entities.get('start_time')}")
            print(f"Attendees to add: {entities.get('attendees')}")
            
            # Check search strategies
            has_date_time = entities.get('date') and entities.get('start_time')
            has_search_term = entities.get('event_query') or entities.get('title')
            
            print(f"\nSearch Strategy Analysis:")
            print(f"Has date+time for Strategy 1: {has_date_time}")
            print(f"Has search term for Strategy 2: {has_search_term}")
            
            if has_date_time:
                print("✅ Would use Strategy 1: Search by date/time window")
            elif has_search_term:
                search_term = entities.get('event_query') or entities.get('title')
                print(f"✅ Would use Strategy 2: Search by term '{search_term}'")
            else:
                print("❌ No strategy available - would ask for more info")
                
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    test_user_scenario()
