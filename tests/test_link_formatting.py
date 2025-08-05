#!/usr/bin/env python3
"""
Test script to verify link formatting fixes
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils import (
    format_view_event_link,
    format_telegram_message,
    safe_format_telegram_message
)

def test_link_formatting():
    """Test the link formatting functions"""
    
    print("Testing Link Formatting:")
    print("=" * 50)
    
    # Test View Event link formatting
    test_urls = [
        "https://calendar.google.com/calendar/event?eid=test123",
        "https://www.google.com/calendar/event?eid=test456",
        "",
        "   ",
        "invalid-url",
        "http://calendar.google.com/test"
    ]
    
    print("Testing format_view_event_link:")
    for i, url in enumerate(test_urls, 1):
        formatted = format_view_event_link(url)
        print(f"  {i}. URL: '{url}' -> '{formatted}'")
    
    print("\nTesting broken link cleanup:")
    broken_messages = [
        "Event created successfully. View Event)",
        "Great! I've scheduled your meeting. [View Event](",
        "Meeting scheduled! [View Event]()",
        "Event ready. [View Event](https://calendar.google.com/test)",
        "Perfect! Your *SWE interview* is scheduled. View Event)"
    ]
    
    for i, msg in enumerate(broken_messages, 1):
        cleaned = format_telegram_message(msg)
        safe_cleaned = safe_format_telegram_message(msg)
        print(f"  {i}. Original: '{msg}'")
        print(f"     Cleaned:  '{cleaned}'")
        print(f"     Safe:     '{safe_cleaned}'")
        print()

if __name__ == "__main__":
    test_link_formatting()
