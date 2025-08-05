#!/usr/bin/env python3
"""
Test script to verify safe Telegram formatting fixes
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils import (
    safe_format_telegram_message, 
    validate_telegram_markdown,
    strip_markdown
)

def test_safe_formatting():
    """Test the safe formatting functions"""
    
    print("Testing Safe Telegram formatting functions:")
    print("=" * 50)
    
    # Test cases that might cause issues
    test_cases = [
        "**Sales meeting** at 5:00 PM",
        "Event with *unmatched asterisk",
        "Event with _unmatched underscore",
        "Event with `unmatched backtick",
        "Event with [unmatched bracket",
        "Event with ]unmatched closing bracket",
        "**Normal bold** and *single bold* text",
        "[View Event](https://calendar.google.com/test)",
        "Complex *text* with **bold** and [link](https://example.com) and `code`",
        "Text with * random * asterisks * everywhere",
    ]
    
    for i, test_text in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test_text}")
        
        # Test validation
        is_valid = validate_telegram_markdown(test_text)
        print(f"  Original valid: {is_valid}")
        
        # Test safe formatting
        safe_formatted = safe_format_telegram_message(test_text)
        print(f"  Safe formatted: {safe_formatted}")
        
        # Test if result is valid
        result_valid = validate_telegram_markdown(safe_formatted)
        print(f"  Result valid: {result_valid}")
        
        # Test strip markdown
        plain_text = strip_markdown(test_text)
        print(f"  Plain text: {plain_text}")

if __name__ == "__main__":
    test_safe_formatting()
