#!/usr/bin/env python3
"""
Test the complete update flow with handlers
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.llm_service import LLMService
from app.telegram.handlers import handle_update_event
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)

def test_update_handler_flow():
    """Test the complete update handler flow"""
    
    print("Testing complete update handler flow...")
    
    # Initialize LLM service
    llm_service = LLMService()
    
    # Test message that was problematic
    test_message = "Update the Sales meeting tomorrow to include john@company.com"
    
    print(f"Testing message: {test_message}")
    
    # Parse the intent
    try:
        intent_result = llm_service.parse_calendar_intent(test_message)
        print(f"Intent: {intent_result['intent']}")
        print(f"Entities: {intent_result['entities']}")
        print(f"Missing: {intent_result['missing']}")
        print(f"Follow-up: {intent_result['follow_up_question']}")
        
        # Check the logic for determining if we need more info
        entities = intent_result.get('entities', {})
        
        # Simulate the handler's decision making
        has_identifying_info = bool(
            entities.get('title') or 
            entities.get('event_query') or 
            (entities.get('date') and entities.get('start_time'))
        )
        
        print(f"\nHandler Analysis:")
        print(f"Has identifying info: {has_identifying_info}")
        print(f"Title: {entities.get('title')}")
        print(f"Event query: {entities.get('event_query')}")
        print(f"Date: {entities.get('date')}")
        print(f"Start time: {entities.get('start_time')}")
        print(f"Attendees to add: {entities.get('attendees')}")
        
        if has_identifying_info:
            print("✅ Handler would proceed to search for matching events")
        else:
            print("❌ Handler would ask for more information")
            
        # Test another problematic case
        print(f"\n{'-'*50}")
        test_message2 = "Add sarah@email.com to the team meeting"
        print(f"Testing message: {test_message2}")
        
        intent_result2 = llm_service.parse_calendar_intent(test_message2)
        print(f"Intent: {intent_result2['intent']}")
        print(f"Entities: {intent_result2['entities']}")
        print(f"Missing: {intent_result2['missing']}")
        
        entities2 = intent_result2.get('entities', {})
        has_identifying_info2 = bool(
            entities2.get('title') or 
            entities2.get('event_query') or 
            (entities2.get('date') and entities2.get('start_time'))
        )
        
        print(f"Has identifying info: {has_identifying_info2}")
        print(f"Title: {entities2.get('title')}")
        print(f"Event query: {entities2.get('event_query')}")
        
        if has_identifying_info2:
            print("✅ Handler would proceed to search for matching events")
        else:
            print("❌ Handler would ask for more information")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_update_handler_flow()
