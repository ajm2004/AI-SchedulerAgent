#!/usr/bin/env python3
"""
Test actual LLM parsing with real API call
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.llm_service import LLMService
import json

def test_actual_llm():
    """Test the actual LLM parsing"""
    
    print("🧠 Testing Actual LLM Parsing")
    print("=" * 50)
    
    llm = LLMService()
    
    # Test the exact message from the user
    test_message = "Create an event a 7pm tomorrow inviting jayappan@gmail.com for CEO meeting. It will be 2 hours long"
    
    print(f"Input: {test_message}")
    print()
    
    try:
        # This will make an actual API call to Gemini
        result = llm.parse_calendar_intent(test_message)
        
        print("LLM Response:")
        print(json.dumps(result, indent=2))
        
        print(f"\n✅ Key Results:")
        entities = result.get('entities', {})
        print(f"Intent: {result.get('intent')}")
        print(f"Title: {entities.get('title')}")
        print(f"Date: {entities.get('date')}")
        print(f"Start Time: {entities.get('start_time')}")
        print(f"Duration: {entities.get('duration')}")
        print(f"Attendees: {entities.get('attendees')}")
        
        # Check if start_time is correct
        start_time = entities.get('start_time')
        if start_time == "19:00":
            print("✅ Time parsing is CORRECT (19:00)")
        elif start_time == "23:00":
            print("❌ Time parsing is WRONG (23:00 instead of 19:00)")
        else:
            print(f"⚠️ Unexpected time format: {start_time}")
            
    except Exception as e:
        print(f"❌ Error calling LLM: {e}")
        print("This might be due to API key or network issues")

if __name__ == "__main__":
    test_actual_llm()
