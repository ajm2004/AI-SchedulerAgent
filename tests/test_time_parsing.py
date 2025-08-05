#!/usr/bin/env python3
"""
Test script for time parsing fixes
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.llm_service import LLMService
import json

def test_time_parsing():
    """Test the LLM service time parsing"""
    
    # Mock LLM service for testing
    llm = LLMService()
    
    # Test cases
    test_cases = [
        "Create an event at 7pm tomorrow inviting jayappan@gmail.com for CEO meeting. It will be 2 hours",
        "Schedule a meeting at 9am tomorrow for 1 hour", 
        "Book a call from 2pm to 4pm on Friday",
        "Create an event at 11pm tonight for dinner",
        "Schedule lunch at 12pm tomorrow"
    ]
    
    print("Testing time parsing...")
    print("=" * 50)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test_case}")
        try:
            # Test the normalization function directly
            if "7pm" in test_case:
                normalized = llm._normalize_time("7pm")
                print(f"  7pm normalized to: {normalized}")
            if "9am" in test_case:
                normalized = llm._normalize_time("9am")  
                print(f"  9am normalized to: {normalized}")
            if "2pm" in test_case:
                normalized = llm._normalize_time("2pm")
                print(f"  2pm normalized to: {normalized}")
            if "4pm" in test_case:
                normalized = llm._normalize_time("4pm")
                print(f"  4pm normalized to: {normalized}")
            if "11pm" in test_case:
                normalized = llm._normalize_time("11pm")
                print(f"  11pm normalized to: {normalized}")
            if "12pm" in test_case:
                normalized = llm._normalize_time("12pm")
                print(f"  12pm normalized to: {normalized}")
                
        except Exception as e:
            print(f"  Error: {e}")

if __name__ == "__main__":
    test_time_parsing()
