#!/usr/bin/env python3
"""
Debug the dateutil.parser issue
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import dateutil.parser as parser
from datetime import datetime, timedelta
import dateparser

def debug_dateutil_parsing():
    """Debug the dateutil.parser behavior"""
    
    print("🕐 Debugging dateutil.parser Time Conversion")
    print("=" * 60)
    
    # Test data from our LLM response
    date_str = "2025-08-05"
    start_time_str = "19:00"
    duration = 120
    
    print(f"Input date: {date_str}")
    print(f"Input time: {start_time_str}")
    print(f"Duration: {duration} minutes")
    print()
    
    # Test different parsing approaches
    test_cases = [
        f"{date_str} {start_time_str}",
        f"{date_str}T{start_time_str}",
        f"{date_str} {start_time_str} GST",
        f"{date_str} {start_time_str} +04:00",
    ]
    
    print("Testing different date/time combinations:")
    for i, test_str in enumerate(test_cases, 1):
        try:
            parsed = parser.parse(test_str)
            print(f"  {i}. '{test_str}' → {parsed}")
            print(f"     UTC: {parsed.isoformat()}")
            print(f"     Local hour: {parsed.hour}")
            print()
        except Exception as e:
            print(f"  {i}. '{test_str}' → ERROR: {e}")
            print()
    
    # Test what happens with our specific case
    print("=" * 60)
    print("SPECIFIC TEST CASE:")
    
    try:
        # This is what the handler is doing
        start_datetime = parser.parse(f"{date_str} {start_time_str}")
        end_datetime = start_datetime + timedelta(minutes=duration)
        
        print(f"Parsed start: {start_datetime}")
        print(f"Calculated end: {end_datetime}")
        print(f"Start hour: {start_datetime.hour} (should be 19)")
        print(f"End hour: {end_datetime.hour} (should be 21)")
        
        # Check timezone info
        print(f"Timezone info: {start_datetime.tzinfo}")
        
        if start_datetime.hour == 19:
            print("✅ Parsing is CORRECT")
        elif start_datetime.hour == 23:
            print("❌ Parsing is WRONG - 7pm became 11pm!")
        else:
            print(f"⚠️ Unexpected hour: {start_datetime.hour}")
            
    except Exception as e:
        print(f"❌ Error in parsing: {e}")

if __name__ == "__main__":
    debug_dateutil_parsing()
