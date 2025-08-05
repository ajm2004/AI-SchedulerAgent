#!/usr/bin/env python3

def _fuzzy_match(query: str, text: str) -> bool:
    """Check if query fuzzy matches text"""
    if not query or not text:
        return False
    
    query = query.lower().strip()
    text = text.lower().strip()
    
    print(f"  Comparing: '{query}' vs '{text}'")
    
    # Direct substring match
    if query in text:
        print(f"  -> Direct substring match: query in text")
        return True
    
    # Check if text is a substring of query (for cases like "Sales progress meeting" vs "Sales progress")
    if text in query:
        print(f"  -> Reverse substring match: text in query")
        return True
    
    # Split into words and check if all query words are in text
    query_words = query.split()
    text_words = text.split()
    
    print(f"  -> Original query words: {query_words}")
    print(f"  -> Text words: {text_words}")
    
    # Remove common descriptive words that don't identify the actual event
    descriptive_words = {'meeting', 'event', 'call', 'session', 'appointment', 'conference', 'discussion'}
    query_words_filtered = [word for word in query_words if word not in descriptive_words]
    
    print(f"  -> Filtered query words: {query_words_filtered}")
    
    # If after filtering we have no words left, use original query
    if not query_words_filtered:
        query_words_filtered = query_words
        print(f"  -> No words left after filtering, using original")
    
    # Check if all meaningful query words appear in the text
    matches = 0
    for q_word in query_words_filtered:
        found = False
        for t_word in text_words:
            if q_word in t_word or t_word in q_word:
                matches += 1
                found = True
                print(f"  -> Found match: '{q_word}' in '{t_word}'")
                break
        if not found:
            print(f"  -> No match for: '{q_word}'")
    
    # Consider it a match if all meaningful words match, or at least 70% of original words
    meaningful_threshold = len(query_words_filtered)
    original_threshold = len(query_words) * 0.7
    
    result = matches >= meaningful_threshold or matches >= original_threshold
    print(f"  -> Matches: {matches}, meaningful_threshold: {meaningful_threshold}, original_threshold: {original_threshold:.2f}")
    print(f"  -> Result: {result}")
    
    return result

# Test various combinations
test_cases = [
    ('Sales progress', 'Sales progress'),
    ('sales progress', 'Sales progress'),
    ('Sales progress meeting', 'Sales progress'),
    ('Sales progress event', 'Sales progress'),
    ('sales progress event', 'Sales progress'),
    ('Sales', 'Sales progress'),
    ('progress', 'Sales progress'),
]

print('Testing fuzzy matching:')
for query, text in test_cases:
    print(f'\nTest: "{query}" vs "{text}"')
    result = _fuzzy_match(query, text)
    print(f'Result: {result}\n' + '='*50)
