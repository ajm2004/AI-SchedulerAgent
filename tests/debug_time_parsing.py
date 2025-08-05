#!/usr/bin/env python3
"""
Debug the actual time parsing issue
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.llm_service import LLMService
import json

def debug_time_parsing():
    """Debug the exact message that's causing issues"""
    
    print("🔍 Debugging Time Parsing Issue")
    print("=" * 50)
    
    # Test the exact message from the user
    test_message = "Create an event a 7pm tomorrow inviting jayappan@gmail.com for CEO meeting. It will be 2 hours long"
    
    print(f"Input message: {test_message}")
    print()
    
    # Test our time normalization function
    llm = LLMService()
    
    print("Testing _normalize_time function:")
    test_times = ["7pm", "19:00", "7:00", "19", "7 pm", "7PM"]
    for time_str in test_times:
        normalized = llm._normalize_time(time_str)
        print(f"  '{time_str}' → '{normalized}'")
    
    print("\nTesting post-processing with mock LLM result:")
    
    # Simulate what the LLM might be returning
    mock_results = [
        {
            "intent": "create_event",
            "entities": {
                "title": "CEO meeting",
                "date": "2025-08-05",
                "start_time": "7pm",  # This might be the issue
                "duration": 120,
                "attendees": ["jayappan@gmail.com"]
            }
        },
        {
            "intent": "create_event", 
            "entities": {
                "title": "CEO meeting",
                "date": "2025-08-05", 
                "start_time": "19:00",  # Correct format
                "duration": 120,
                "attendees": ["jayappan@gmail.com"]
            }
        }
    ]
    
    for i, mock_result in enumerate(mock_results, 1):
        print(f"\nTest {i} - Start time: '{mock_result['entities']['start_time']}'")
        processed = llm._post_process_entities(mock_result)
        print(f"After post-processing: '{processed['entities']['start_time']}'")
        
        # Check if the time is being parsed correctly
        entities = processed['entities']
        print(f"Final entities:")
        print(f"  Title: {entities['title']}")
        print(f"  Date: {entities['date']}")
        print(f"  Start Time: {entities['start_time']}")
        print(f"  Duration: {entities['duration']}")

if __name__ == "__main__":
    debug_time_parsing()
