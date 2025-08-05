#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.llm_service import LLMService

def test_llm_parsing():
    llm = LLMService()
    
    test_messages = [
        "Update the Sales progress meeting at 6pm tomorrow to include jayappan@yahoo.com (Jayakumar)",
        "Update the Sales progress event tomorrow to include jayappan@yahoo.com (Jayakumar)", 
        "Update the event Sales progress tomorrow to include jayappan@yahoo.com (Jayakumar)",
        "Update Sales progress at 6pm tomorrow to include jayappan@yahoo.com",
    ]
    
    print("Testing LLM parsing:")
    for msg in test_messages:
        print(f"\nMessage: {msg}")
        try:
            result = llm.parse_calendar_intent(msg)
            print(f"Intent: {result['intent']}")
            print(f"Title: {result['entities'].get('title')}")
            print(f"Event Query: {result['entities'].get('event_query')}")
            print(f"Date: {result['entities'].get('date')}")
            print(f"Time: {result['entities'].get('start_time')}")
            print(f"Attendees: {result['entities'].get('attendees')}")
            print(f"Confidence: {result['confidence']}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    test_llm_parsing()
