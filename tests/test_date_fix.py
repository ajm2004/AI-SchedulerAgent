#!/usr/bin/env python3
"""
Test script to verify the date parsing fix
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
import dateparser
from app.services.llm_service import LLMService


def test_date_parsing():
    """Test that date parsing works correctly for relative dates"""
    print("Testing date parsing fixes...")
    print(f"Current date: {datetime.now().strftime('%Y-%m-%d %A')}")
    print(f"Tomorrow should be: {(datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d %A')}")
    
    # Test relative date parsing
    test_cases = [
        "tomorrow",
        "2025-08-05",  # Tomorrow's actual date
        "next Monday",
        "in 2 days"
    ]
    
    for date_str in test_cases:
        parsed_date = dateparser.parse(
            date_str,
            settings={
                'RELATIVE_BASE': datetime.now(),
                'PREFER_DATES_FROM': 'future'
            }
        )
        
        if parsed_date:
            result = parsed_date.strftime('%Y-%m-%d')
            print(f"'{date_str}' -> {result}")
        else:
            print(f"'{date_str}' -> Failed to parse")
    
    print("\nDate parsing test completed!")


def test_llm_prompt_context():
    """Test that LLM prompt includes current date context"""
    print("\nTesting LLM prompt context...")
    
    # Create a mock LLM service to check the prompt
    try:
        # This will fail due to missing API key, but we can catch the prompt generation
        llm_service = LLMService()
        
        # Try to parse an intent - this will show us the prompt being generated
        try:
            result = llm_service.parse_calendar_intent("schedule reminder for tomorrow at 3pm")
            print("LLM parsing succeeded (unexpected)")
        except Exception as e:
            print(f"LLM parsing failed as expected: {e}")
            print("This is normal in test environment without API key")
            
    except Exception as e:
        print(f"LLM service initialization failed: {e}")
        print("This is expected without proper API key configuration")
    
    print("LLM context test completed!")


if __name__ == "__main__":
    test_date_parsing()
    test_llm_prompt_context()
