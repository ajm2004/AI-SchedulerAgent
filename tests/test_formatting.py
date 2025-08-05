#!/usr/bin/env python3
"""
Test script to verify Telegram formatting fixes
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils import (
    format_telegram_message, 
    format_view_event_link, 
    format_availability_response,
    format_event_creation_response,
    format_conflict_message
)

def test_formatting():
    """Test the formatting functions"""
    
    print("Testing Telegram formatting functions:")
    print("=" * 50)
    
    # Test basic message formatting
    test_message = "**Sales meeting** at 5:00 PM with [View Event](https://calendar.google.com/test)"
    formatted_message = format_telegram_message(test_message)
    print(f"Original: {test_message}")
    print(f"Formatted: {formatted_message}")
    print()
    
    # Test view event link
    event_url = "https://calendar.google.com/calendar/event?eid=test123"
    view_link = format_view_event_link(event_url)
    print(f"View Event Link: {view_link}")
    print()
    
    # Test availability response
    events = [
        {
            'title': 'Sales meeting',
            'start': '5:00 PM',
            'location': 'Google Meet'
        }
    ]
    availability = format_availability_response(events, "Tuesday, August 5, 2025", "around 6 PM")
    print("Availability Response:")
    print(availability)
    print()
    
    # Test event creation response
    creation_response = format_event_creation_response(
        "Sales progress", 
        "August 5th, 2025", 
        "2 PM to 4 PM GMT+4",
        "https://calendar.google.com/calendar/event?eid=test456"
    )
    print("Event Creation Response:")
    print(creation_response)
    print()
    
    # Test conflict message
    conflicting_events = [
        {
            'title': 'Team standup',
            'start': '2:00 PM',
            'end': '2:30 PM',
            'location': 'Conference Room A'
        }
    ]
    conflict_msg = format_conflict_message("Sales progress meeting", conflicting_events)
    print("Conflict Message:")
    print(conflict_msg)
    print()

if __name__ == "__main__":
    test_formatting()
