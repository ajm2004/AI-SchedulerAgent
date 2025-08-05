#!/usr/bin/env python3
"""
Test fuzzy matching logic
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def _fuzzy_match(query: str, text: str) -> bool:
    """Check if query fuzzy matches text"""
    if not query or not text:
        return False
    
    query = query.lower().strip()
    text = text.lower().strip()
    
    # Direct substring match
    if query in text:
        return True
    
    # Split into words and check if all query words are in text
    query_words = query.split()
    text_words = text.split()
    
    # Check if all query words appear in the text
    matches = 0
    for q_word in query_words:
        for t_word in text_words:
            if q_word in t_word or t_word in q_word:
                matches += 1
                break
    
    # Consider it a match if most words match
    return matches >= len(query_words) * 0.7  # At least 70% of words match


def test_fuzzy_matching():
    """Test fuzzy matching scenarios"""
    
    test_cases = [
        ("sales progress", "Sales Progress Meeting", True),
        ("sales progress", "Sales progress meeting at 6pm", True),
        ("sales", "Sales Progress Meeting", True),
        ("progress", "Sales Progress Meeting", True),
        ("meeting", "Sales Progress Meeting", True),
        ("team meeting", "Daily Team Standup Meeting", True),
        ("standup", "Daily Team Standup Meeting", True),
        ("client call", "Client Weekly Call - Project Update", True),
        ("weekly call", "Client Weekly Call - Project Update", True),
        ("xyz event", "Sales Progress Meeting", False),
        ("unrelated", "Sales Progress Meeting", False),
    ]
    
    print("Testing fuzzy matching logic...")
    print("-" * 50)
    
    for query, text, expected in test_cases:
        result = _fuzzy_match(query, text)
        status = "✅" if result == expected else "❌"
        print(f"{status} Query: '{query}' | Text: '{text}' | Expected: {expected} | Got: {result}")
    
    print("-" * 50)
    print("Fuzzy matching test completed!")

if __name__ == "__main__":
    test_fuzzy_matching()
