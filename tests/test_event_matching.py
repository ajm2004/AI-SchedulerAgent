#!/usr/bin/env python3

def _fuzzy_match(query: str, text: str) -> bool:
    """Check if query fuzzy matches text - IMPROVED VERSION"""
    if not query or not text:
        return False
    
    query = query.lower().strip()
    text = text.lower().strip()
    
    # Direct substring match
    if query in text:
        return True
    
    # Check if text is a substring of query (for cases like "Sales progress meeting" vs "Sales progress")
    if text in query:
        return True
    
    # Split into words and check if all query words are in text
    query_words = query.split()
    text_words = text.split()
    
    # Remove common descriptive words that don't identify the actual event
    descriptive_words = {'meeting', 'event', 'call', 'session', 'appointment', 'conference', 'discussion'}
    query_words_filtered = [word for word in query_words if word not in descriptive_words]
    
    # If after filtering we have no words left, use original query
    if not query_words_filtered:
        query_words_filtered = query_words
    
    # Check if all meaningful query words appear in the text
    matches = 0
    for q_word in query_words_filtered:
        for t_word in text_words:
            if q_word in t_word or t_word in q_word:
                matches += 1
                break
    
    # Consider it a match if all meaningful words match, or at least 70% of original words
    meaningful_threshold = len(query_words_filtered)
    original_threshold = len(query_words) * 0.7
    
    return matches >= meaningful_threshold or matches >= original_threshold

def test_event_matching():
    """Test how the event matching would work for the user's scenario"""
    
    # Simulate the event from Google Calendar (what we have)
    calendar_event = {
        'id': 'test123',
        'title': 'Sales progress',
        'start': '2025-08-05T18:00:00+04:00',  # 6 PM GST
        'end': '2025-08-05T20:00:00+04:00',   # 8 PM GST
        'attendees': [{'email': 'ashajk2001@yahoo.com'}]
    }
    
    # Simulate the parsed entities from LLM (what user wants)
    user_queries = [
        {
            'intent': 'update_event',
            'entities': {
                'title': 'Sales progress meeting',
                'date': '2025-08-05',
                'start_time': '18:00',
                'attendees': ['jayappan@yahoo.com'],
                'event_query': 'Sales progress meeting'
            }
        },
        {
            'intent': 'update_event', 
            'entities': {
                'title': 'Sales progress event',
                'date': '2025-08-05',
                'start_time': '18:00',
                'attendees': ['jayappan@yahoo.com'],
                'event_query': 'Sales progress event'
            }
        },
        {
            'intent': 'update_event',
            'entities': {
                'title': 'Sales progress',
                'date': '2025-08-05', 
                'start_time': '18:00',
                'attendees': ['jayappan@yahoo.com'],
                'event_query': 'Sales progress'
            }
        }
    ]
    
    print("Testing event matching scenarios:")
    print(f"Calendar Event: '{calendar_event['title']}'")
    print("="*60)
    
    for i, query in enumerate(user_queries, 1):
        entities = query['entities']
        query_title = entities.get('title', '').lower()
        event_query = entities.get('event_query', '').lower()
        event_title = calendar_event['title'].lower()
        
        print(f"\nScenario {i}:")
        print(f"  User query title: '{entities.get('title')}'")
        print(f"  User event_query: '{entities.get('event_query')}'")
        print(f"  Calendar event title: '{calendar_event['title']}'")
        
        # Test matching by title
        title_match = _fuzzy_match(query_title, event_title) if query_title else False
        print(f"  Title match: {title_match}")
        
        # Test matching by event_query  
        query_match = _fuzzy_match(event_query, event_title) if event_query else False
        print(f"  Query match: {query_match}")
        
        # Final result
        match_found = title_match or query_match
        print(f"  RESULT: {'✅ MATCH FOUND' if match_found else '❌ NO MATCH'}")
        
        if match_found:
            print(f"  -> Would update event to add {entities.get('attendees')}")

if __name__ == "__main__":
    test_event_matching()
