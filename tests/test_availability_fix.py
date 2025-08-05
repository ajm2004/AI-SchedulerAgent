#!/usr/bin/env python3

"""
Test script to verify that availability queries are correctly parsed
"""

import sys
import os
import json

# Add the app directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from app.services import LLMService

def test_availability_parsing():
    """Test that availability queries are correctly parsed"""
    llm_service = LLMService()
    
    test_cases = [
        {
            "query": "do I have any event at 6pm today?",
            "expected_intent": "get_availability",
            "expected_date": "2025-08-05",
            "expected_start_time": "18:00"
        },
        {
            "query": "Am I free at 3pm tomorrow?",
            "expected_intent": "get_availability",
            "expected_date": "2025-08-06",
            "expected_start_time": "15:00"
        },
        {
            "query": "Check if I have anything scheduled at 9am on Friday",
            "expected_intent": "get_availability",
            "expected_date": "2025-08-08",
            "expected_start_time": "09:00"
        },
        {
            "query": "What's my schedule like between 2pm and 4pm today?",
            "expected_intent": "get_availability",
            "expected_date": "2025-08-05",
            "expected_start_time": "14:00",
            "expected_end_time": "16:00"
        }
    ]
    
    print("Testing availability query parsing...")
    print("=" * 50)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest {i}: '{test_case['query']}'")
        
        try:
            result = llm_service.parse_calendar_intent(test_case['query'])
            
            print(f"Result: {json.dumps(result, indent=2)}")
            
            # Check intent
            if result['intent'] == test_case['expected_intent']:
                print("✅ Intent correct")
            else:
                print(f"❌ Intent wrong. Expected: {test_case['expected_intent']}, Got: {result['intent']}")
            
            # Check entities
            entities = result.get('entities', {})
            
            if entities.get('date') == test_case['expected_date']:
                print("✅ Date correct")
            else:
                print(f"❌ Date wrong. Expected: {test_case['expected_date']}, Got: {entities.get('date')}")
            
            if entities.get('start_time') == test_case['expected_start_time']:
                print("✅ Start time correct")
            else:
                print(f"❌ Start time wrong. Expected: {test_case['expected_start_time']}, Got: {entities.get('start_time')}")
            
            if 'expected_end_time' in test_case:
                if entities.get('end_time') == test_case['expected_end_time']:
                    print("✅ End time correct")
                else:
                    print(f"❌ End time wrong. Expected: {test_case['expected_end_time']}, Got: {entities.get('end_time')}")
            
        except Exception as e:
            print(f"❌ Error parsing query: {e}")
        
        print("-" * 30)

if __name__ == "__main__":
    test_availability_parsing()
