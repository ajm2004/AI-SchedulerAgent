#!/usr/bin/env python3
"""
Test script to verify update intent parsing
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.llm_service import LLMService
import json

def test_update_intent():
    """Test the update intent parsing"""
    
    # Test message
    message = "Update the Sales progress meeting at 6pm tomorrow to include jayappan@yahoo.com (Jayakumar)"
    
    # Create LLM service
    llm_service = LLMService()
    
    print(f"Testing message: {message}")
    print("-" * 50)
    
    # Test fallback parsing first
    fallback_result = llm_service._fallback_parse(message)
    print("Fallback parsing result:")
    print(json.dumps(fallback_result, indent=2))
    print("-" * 50)
    
    # Test full parsing (will use Gemini if API key is available)
    try:
        full_result = llm_service.parse_calendar_intent(message)
        print("Full LLM parsing result:")
        print(json.dumps(full_result, indent=2))
    except Exception as e:
        print(f"Full parsing failed (expected if no API key): {e}")
        print("Using fallback result for analysis")
        full_result = fallback_result
    
    print("-" * 50)
    
    # Analyze the result
    print("Analysis:")
    print(f"Intent: {full_result.get('intent')}")
    print(f"Confidence: {full_result.get('confidence')}")
    print(f"Event query: {full_result.get('entities', {}).get('event_query')}")
    print(f"Title: {full_result.get('entities', {}).get('title')}")
    print(f"Date: {full_result.get('entities', {}).get('date')}")
    print(f"Start time: {full_result.get('entities', {}).get('start_time')}")
    print(f"Attendees: {full_result.get('entities', {}).get('attendees')}")
    print(f"Missing: {full_result.get('missing')}")
    print(f"Follow-up: {full_result.get('follow_up_question')}")
    
    # Check if the parsing is correct
    expected_intent = "update_event"
    expected_attendees = ["jayappan@yahoo.com"]
    
    if full_result.get('intent') == expected_intent:
        print("✅ Intent correctly identified as update_event")
    else:
        print(f"❌ Intent should be {expected_intent}, got {full_result.get('intent')}")
    
    if full_result.get('entities', {}).get('attendees') == expected_attendees:
        print("✅ Attendees correctly extracted")
    else:
        print(f"❌ Attendees should be {expected_attendees}, got {full_result.get('entities', {}).get('attendees')}")

if __name__ == "__main__":
    test_update_intent()
