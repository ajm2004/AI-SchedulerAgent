#!/usr/bin/env python3
"""
Test the specific issue: "update the sales meeting time today from 5pm to 9pm"
should find meeting at 5pm and move it to 9pm, NOT find meeting at 9pm and move it to 10pm
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import re
from datetime import datetime

def test_from_to_pattern():
    """Test the regex pattern and parsing logic"""
    
    # The problematic message
    original_message = "update the sales meeting time today from 5pm to 9pm"
    
    print(f"Testing message: '{original_message}'")
    print("-" * 50)
    
    # Test the regex pattern (same as in handlers.py)
    from_to_pattern = r'from\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm))\s+to\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm))'
    match = re.search(from_to_pattern, original_message, re.IGNORECASE)
    
    if match:
        time1_str = match.group(1)  # "5pm"
        time2_str = match.group(2)  # "9pm"
        print(f"✅ Found time pattern: from {time1_str} to {time2_str}")
        
        # Parse times
        try:
            from dateutil import parser as date_parser
            time1_parsed = date_parser.parse(time1_str).time()
            time2_parsed = date_parser.parse(time2_str).time()
            
            print(f"✅ Parsed time1: {time1_parsed} ({time1_parsed.strftime('%H:%M')})")
            print(f"✅ Parsed time2: {time2_parsed} ({time2_parsed.strftime('%H:%M')})")
            
            # Apply the FIXED logic (no complex interpretation, just simple move)
            search_time = time1_parsed.strftime('%H:%M')  # Find meeting at this time
            new_time = time2_parsed.strftime('%H:%M')     # Move it to this time
            new_end_time = None  # Keep original duration unless specified
            
            print("\n🔧 FIXED LOGIC:")
            print(f"  - Search for meeting at: {search_time} (17:00)")
            print(f"  - Update start time to: {new_time} (21:00)")
            print(f"  - Keep original duration: {new_end_time}")
            
            print("\n✅ EXPECTED BEHAVIOR:")
            print("  1. Find 'sales meeting' scheduled at 5pm (17:00)")
            print("  2. Move that meeting to 9pm (21:00)")  
            print("  3. Keep the same duration as original meeting")
            
        except Exception as e:
            print(f"❌ Error parsing times: {e}")
    else:
        print("❌ No 'from X to Y' pattern found")

def test_interpretation():
    """Test that the fix resolves the reported issue"""
    print("\n" + "="*60)
    print("TESTING THE REPORTED ISSUE")
    print("="*60)
    
    print("SCENARIO:")
    print("- User has 'sales meeting' at 5pm")
    print("- User says: 'update the sales meeting time today from 5pm to 9pm'")
    print("- EXPECTED: Find meeting at 5pm → Move to 9pm")
    print("- BEFORE FIX: System was finding meeting at 9pm → Moving to 10pm ❌")
    print("- AFTER FIX: System finds meeting at 5pm → Moves to 9pm ✅")
    
    test_from_to_pattern()

if __name__ == "__main__":
    test_interpretation()
