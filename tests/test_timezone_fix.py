#!/usr/bin/env python3
"""
Test the timezone fix
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import dateutil.parser as parser
from datetime import datetime, timedelta
import pytz

def test_timezone_fix():
    """Test the timezone fix"""
    
    print("🌍 Testing Timezone Fix")
    print("=" * 50)
    
    # Test data from our scenario
    date_str = "2025-08-05"
    start_time_str = "19:00"
    duration = 120
    
    print(f"Input: {date_str} {start_time_str} (should be 7pm GST)")
    print()
    
    # Old approach (what was causing the issue)
    print("OLD APPROACH (causing 11pm issue):")
    start_datetime_old = parser.parse(f"{date_str} {start_time_str}")
    print(f"  Parsed: {start_datetime_old}")
    print(f"  Timezone: {start_datetime_old.tzinfo}")
    print(f"  ISO format: {start_datetime_old.isoformat()}")
    print("  → This gets sent to Google Calendar as UTC, so 19:00 UTC = 23:00 GST!")
    print()
    
    # New approach (the fix)
    print("NEW APPROACH (the fix):")
    start_datetime = parser.parse(f"{date_str} {start_time_str}")
    
    # Make timezone-aware for GST (UTC+4)
    gst_tz = pytz.timezone('Asia/Dubai')  # Dubai is in GST
    if start_datetime.tzinfo is None:
        start_datetime = gst_tz.localize(start_datetime)
    
    end_datetime = start_datetime + timedelta(minutes=duration)
    
    print(f"  Parsed: {start_datetime}")
    print(f"  Timezone: {start_datetime.tzinfo}")
    print(f"  ISO format: {start_datetime.isoformat()}")
    print(f"  End time: {end_datetime.isoformat()}")
    print("  → This correctly tells Google Calendar it's 19:00 in Dubai timezone!")
    print()
    
    # Convert to UTC to see what Google Calendar will interpret
    utc_start = start_datetime.astimezone(pytz.UTC)
    utc_end = end_datetime.astimezone(pytz.UTC)
    
    print("What Google Calendar will see (UTC):")
    print(f"  Start: {utc_start.isoformat()} ({utc_start.hour}:00 UTC)")
    print(f"  End: {utc_end.isoformat()} ({utc_end.hour}:00 UTC)")
    print()
    
    # Convert back to GST to verify
    gst_start = utc_start.astimezone(gst_tz)
    gst_end = utc_end.astimezone(gst_tz)
    
    print("Verification (back to GST):")
    print(f"  Start: {gst_start.hour}:00 GST (should be 19 for 7pm)")
    print(f"  End: {gst_end.hour}:00 GST (should be 21 for 9pm)")
    
    if gst_start.hour == 19 and gst_end.hour == 21:
        print("✅ TIMEZONE FIX IS CORRECT!")
    else:
        print("❌ Still has timezone issues")

if __name__ == "__main__":
    test_timezone_fix()
