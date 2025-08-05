#!/usr/bin/env python3
"""
Test script to verify the bot's update behavior
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.llm_service import LLMService
import asyncio

def test_update_scenarios():
    """Test various update scenarios to see if bot asks for unnecessary info"""
    
    print("Testing LLM parsing for update scenarios...")
    
    # Initialize LLM service
    llm_service = LLMService()
    
    test_cases = [
        "Update the Sales meeting tomorrow to include john@company.com",
        "Add sarah@email.com to the team standup on Friday",
        "Change the location of my 3pm meeting to Room B",
        "Move the client call from 2pm to 3pm tomorrow",
        "Update the project review meeting to include more details",
        "Add multiple attendees to the board meeting: john@company.com, sarah@email.com"
    ]
    
    for i, message in enumerate(test_cases, 1):
        print(f"\n--- Test Case {i} ---")
        print(f"Input: {message}")
        
        try:
            result = llm_service.parse_calendar_intent(message)
            print(f"Intent: {result['intent']}")
            print(f"Entities: {result['entities']}")
            print(f"Missing: {result['missing']}")
            print(f"Follow-up: {result['follow_up_question']}")
            
            # Check if it's asking for end_time when it shouldn't
            if 'end_time' in result.get('missing', []):
                print("❌ WARNING: Bot is asking for end_time when it shouldn't!")
            else:
                print("✅ Good: Not asking for unnecessary end_time")
                
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_update_scenarios()
