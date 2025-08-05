"""
Large Language Model service for natural language understanding
"""

import google.generativeai as genai
from typing import Dict, Any, List, Optional
import json
import re
import logging
from datetime import datetime, timedelta
import dateparser

from app.config import settings
from app.utils import safe_format_telegram_message

logger = logging.getLogger(__name__)


class LLMService:
    """Service for LLM-powered natural language understanding"""
    
    def __init__(self):
        genai.configure(api_key=settings.gemini_api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')
    
    def parse_calendar_intent(self, message: str, context: List[str] = None) -> Dict[str, Any]:
        """Parse user message to extract calendar intent and entities"""
        
        # Build context
        context_str = ""
        if context:
            context_str = "\n".join([f"- {msg}" for msg in context[-5:]])  # Last 5 messages
        
        # Get current date for context
        current_date = datetime.now().strftime('%Y-%m-%d')
        current_day = datetime.now().strftime('%A, %B %d, %Y')
        
        prompt = f"""
You are an AI assistant that helps users manage their Google Calendar. 

IMPORTANT CONTEXT:
- Timezone is always GST (UAE) unless user mentions otherwise
- Today is {current_day} ({current_date})
- When users say "tomorrow", it means {(datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')}
- When users say "next week", it refers to the week starting from {(datetime.now() + timedelta(days=7-datetime.now().weekday())).strftime('%Y-%m-%d')}
- Time format: Use 24-hour format (HH:MM). Examples: 7pm = 19:00, 7am = 07:00, 11pm = 23:00, 11am = 11:00
- Be very careful with time conversion: 7pm is 19:00, NOT 23:00!

Analyze the user's message and extract:

1. Intent: What action does the user want to perform?
   - create_event: Create a new calendar event
   - update_event: Modify an existing event
   - delete_event: Remove an event (be liberal here - if user provides event name + date/time, that's usually enough)
   - list_events: Show events
   - search_events: Find specific events
   - get_availability: Check free/busy time
   - add_meet_link: Add Google Meet link to an existing event
   - unclear: Intent is not clear, need more information

2. Entities: Extract relevant information from the message:
   - title: Event title/summary (for delete/update operations, extract the CORE event name without descriptive words like 'meeting', 'event', 'call')
   - date: Event date (format as YYYY-MM-DD)
   - start_time: Start time (format as HH:MM)
   - end_time: End time (format as HH:MM)
   - duration: Event duration in minutes (if no end_time)
   - description: Event description
   - location: Event location
   - attendees: List of email addresses (for updates, these are attendees to ADD to the event)
   - timezone: Timezone (default to user's timezone)
   - recurrence: Recurring pattern (daily, weekly, monthly, etc.)
   - add_google_meet: Boolean - true if user requests video call, Google Meet, virtual meeting, online meeting, or similar
   - event_query: Search terms for finding events (extract the core event name, remove generic words like 'meeting', 'event', 'call')

3. Confidence: How confident are you in the extraction (0-100)?

4. Missing: What information is missing that you need to ask the user?
   - For DELETE operations: Only mark as missing if user provides NO identifying information (no title, no date, no time)
   - For CREATE operations: Mark missing if no title, date, or time
   - For UPDATE operations: Only mark as missing if no way to identify the event to update (no title, date, or time)
   - For LIST/SEARCH operations: These rarely need additional info

Previous conversation context:
{context_str}

Current user message: "{message}"

Respond with a JSON object in this exact format:
{{
    "intent": "create_event|update_event|delete_event|list_events|search_events|get_availability|add_meet_link|unclear",
    "entities": {{
        "title": "event title or null",
        "date": "YYYY-MM-DD or null",
        "start_time": "HH:MM or null",
        "end_time": "HH:MM or null", 
        "duration": "minutes as integer or null",
        "description": "description or null",
        "location": "location or null",
        "attendees": ["email1@example.com", "email2@example.com"] or [],
        "timezone": "timezone or null",
        "recurrence": "pattern or null",
        "event_query": "search terms or event title for deletion or null"
    }},
    "confidence": 85,
    "missing": ["list of missing required information"],
    "follow_up_question": "Question to ask user for missing info or null"
}}

EXAMPLES:
User: "Create an event at 7pm tomorrow inviting jayappan@gmail.com for CEO meeting. It will be 2 hours"
Response: {{"intent": "create_event", "entities": {{"title": "CEO meeting", "date": "2025-08-05", "start_time": "19:00", "duration": 120, "attendees": ["jayappan@gmail.com"]}}, "confidence": 95, "missing": [], "follow_up_question": null}}

User: "Schedule a video call at 9am tomorrow for 1 hour"
Response: {{"intent": "create_event", "entities": {{"title": "video call", "date": "2025-08-05", "start_time": "09:00", "duration": 60, "add_google_meet": true}}, "confidence": 90, "missing": [], "follow_up_question": null}}

User: "Book a Google Meet meeting from 2pm to 4pm on Friday"
Response: {{"intent": "create_event", "entities": {{"title": "meeting", "date": "2025-08-08", "start_time": "14:00", "end_time": "16:00", "add_google_meet": true}}, "confidence": 90, "missing": [], "follow_up_question": null}}

User: "Create an online meeting with John tomorrow at 3pm"
Response: {{"intent": "create_event", "entities": {{"title": "meeting with John", "date": "2025-08-05", "start_time": "15:00", "add_google_meet": true}}, "confidence": 85, "missing": [], "follow_up_question": null}}

User: "Schedule a virtual standup for the team at 10am Monday"
Response: {{"intent": "create_event", "entities": {{"title": "standup for the team", "date": "2025-08-04", "start_time": "10:00", "add_google_meet": true}}, "confidence": 85, "missing": [], "follow_up_question": null}}

User: "Add a Google Meet link to my CEO meeting tomorrow"
Response: {{"intent": "add_meet_link", "entities": {{"title": "CEO meeting", "date": "2025-08-05", "event_query": "CEO meeting"}}, "confidence": 85, "missing": [], "follow_up_question": null}}

User: "Add video call to the sales meeting on Friday at 3pm"
Response: {{"intent": "add_meet_link", "entities": {{"title": "sales meeting", "date": "2025-08-08", "start_time": "15:00", "event_query": "sales meeting"}}, "confidence": 85, "missing": [], "follow_up_question": null}}

User: "Delete the Complete CW event scheduled at 7pm tomorrow"
Response: {{"intent": "delete_event", "entities": {{"title": "Complete CW", "date": "2025-08-05", "start_time": "19:00", "event_query": "Complete CW"}}, "confidence": 90, "missing": [], "follow_up_question": null}}

User: "Delete the event named Complete CW from 7 to 9pm tomorrow, 5th August 2025"  
Response: {{"intent": "delete_event", "entities": {{"title": "Complete CW", "date": "2025-08-05", "start_time": "19:00", "end_time": "21:00", "event_query": "Complete CW"}}, "confidence": 95, "missing": [], "follow_up_question": null}}

User: "Cancel my meeting"
Response: {{"intent": "delete_event", "entities": {{"event_query": "meeting"}}, "confidence": 60, "missing": ["specific event details"], "follow_up_question": "Which meeting would you like to cancel? Could you provide the date and time or event title?"}}

User: "Show me my events tomorrow"
Response: {{"intent": "list_events", "entities": {{"date": "2025-08-05"}}, "confidence": 95, "missing": [], "follow_up_question": null}}

User: "What events do I have on August 5th?"
Response: {{"intent": "list_events", "entities": {{"date": "2025-08-05"}}, "confidence": 95, "missing": [], "follow_up_question": null}}

User: "List my events"
Response: {{"intent": "list_events", "entities": {{}}, "confidence": 90, "missing": [], "follow_up_question": null}}

User: "Update the Sales progress meeting at 6pm tomorrow to include jayappan@yahoo.com (Jayakumar)"
Response: {{"intent": "update_event", "entities": {{"title": "Sales progress", "date": "2025-08-05", "start_time": "18:00", "attendees": ["jayappan@yahoo.com"], "event_query": "Sales progress"}}, "confidence": 95, "missing": [], "follow_up_question": null}}

User: "Add john@company.com to the team meeting on Friday"
Response: {{"intent": "update_event", "entities": {{"title": "team meeting", "date": "2025-08-08", "attendees": ["john@company.com"], "event_query": "team meeting"}}, "confidence": 85, "missing": [], "follow_up_question": null}}

User: "Change the location of my meeting tomorrow to Conference Room B"
Response: {{"intent": "update_event", "entities": {{"date": "2025-08-05", "location": "Conference Room B", "event_query": "meeting"}}, "confidence": 80, "missing": [], "follow_up_question": null}}

User: "Do I have any event at 6pm today?"
Response: {{"intent": "get_availability", "entities": {{"date": "2025-08-05", "start_time": "18:00"}}, "confidence": 95, "missing": [], "follow_up_question": null}}

User: "Am I free at 3pm tomorrow?"
Response: {{"intent": "get_availability", "entities": {{"date": "2025-08-05", "start_time": "15:00"}}, "confidence": 95, "missing": [], "follow_up_question": null}}

User: "Check if I have anything scheduled at 9am on Friday"
Response: {{"intent": "get_availability", "entities": {{"date": "2025-08-08", "start_time": "09:00"}}, "confidence": 95, "missing": [], "follow_up_question": null}}

User: "What's my schedule like between 2pm and 4pm today?"
Response: {{"intent": "get_availability", "entities": {{"date": "2025-08-05", "start_time": "14:00", "end_time": "16:00"}}, "confidence": 95, "missing": [], "follow_up_question": null}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response.text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                
                # Post-process entities
                result = self._post_process_entities(result)
                
                logger.info(f"Parsed intent: {result['intent']} with confidence {result['confidence']}")
                return result
            else:
                logger.warning("Could not extract JSON from LLM response")
                return self._fallback_parse(message)
                
        except Exception as e:
            logger.error(f"Error parsing intent with LLM: {e}")
            return self._fallback_parse(message)
    
    def generate_response(self, intent_result: Dict[str, Any], calendar_result: Dict[str, Any] = None) -> str:
        """Generate natural language response based on intent and calendar operation result"""
        
        prompt = f"""
You are a helpful calendar assistant. Generate a natural, conversational response to the user based on:

Intent parsing result: {json.dumps(intent_result, indent=2)}
Calendar operation result: {json.dumps(calendar_result, indent=2) if calendar_result else 'None'}

Guidelines:
- Be conversational and friendly
- If successful, confirm what was done
- If there was an error, explain it clearly and suggest next steps
- If information is missing, ask for it naturally
- If the intent was unclear, ask for clarification
- Keep responses concise but helpful
- Don't mention technical details like APIs or databases
- For formatting: Use single asterisks (*text*) for bold text, not double asterisks (**)
- DO NOT include View Event links in your response - they will be added automatically
- Always format links properly for better user experience
- Format event titles in bold using single asterisks
- Use proper Telegram markdown formatting
- When Google Meet links are added, mention the video meeting capability

Examples:
- "Great! I've created your *meeting with John* on Tuesday at 3 PM with Google Meet."
- "Perfect! Your *video call* is scheduled for tomorrow at 2 PM."
- "I'd be happy to schedule that for you! What time would you like the meeting?"
- "I found 3 events for next week. Here they are: ..."
- "I couldn't find any events matching 'team meeting'. Could you be more specific?"
- "✅ Google Meet link added to your *project review* meeting!"

Generate an appropriate response:
"""
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Post-process to ensure proper formatting
            response_text = self._format_for_telegram(response_text, calendar_result)
            
            return response_text
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return self._fallback_response(intent_result, calendar_result)
    
    def _format_for_telegram(self, response_text: str, calendar_result: Dict[str, Any] = None) -> str:
        """Format response for proper Telegram markdown display"""
        if not response_text:
            return response_text
        
        # Format links properly first
        response_text = self._format_links_in_response(response_text, calendar_result)
        
        # Use the safe utility function for general formatting
        response_text = safe_format_telegram_message(response_text)
        
        return response_text
    
    def _format_links_in_response(self, response_text: str, calendar_result: Dict[str, Any] = None) -> str:
        """Format URLs in response as proper markdown links"""
        if not calendar_result:
            return response_text
            
        # Look for event URLs and Meet links in calendar result
        event_url = None
        meet_link = None
        
        if isinstance(calendar_result, dict):
            event_url = calendar_result.get('event_url') or calendar_result.get('htmlLink')
            meet_link = calendar_result.get('meet_link')
        
        logger.debug(f"Formatting links - event_url: {event_url}, meet_link: {meet_link}")
        logger.debug(f"Response before formatting: {response_text}")
        
        # Add Google Meet link if available
        if meet_link and meet_link.strip():
            meet_link = meet_link.strip()
            if meet_link.startswith(('http://', 'https://')) and '[Join Meeting]' not in response_text:
                response_text += f"\n\n🔗 [Join Meeting]({meet_link})"
                logger.debug(f"Added Meet link: {meet_link}")
        
        # Add event URL if available
        if event_url and event_url.strip():
            # Clean the URL
            event_url = event_url.strip()
            
            # If the response doesn't already contain a proper View Event link, add it
            if event_url.startswith(('http://', 'https://')) and '[View Event]' not in response_text:
                response_text += f"\n\n🔗 [View Event]({event_url})"
                logger.debug(f"Added View Event link: {event_url}")
        
        # Replace any remaining raw URLs with markdown links
        url_pattern = r'https?://[^\s\])]+'
        
        def replace_url(match):
            url = match.group()
            if 'calendar.google.com' in url or 'google.com/calendar' in url:
                # Only replace if not already formatted
                if f'[View Event]({url})' not in response_text:
                    return f"[View Event]({url})"
            return url
        
        response_text = re.sub(url_pattern, replace_url, response_text)
        
        logger.debug(f"Response after formatting: {response_text}")
        return response_text
    
    def _post_process_entities(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Post-process extracted entities"""
        entities = result.get('entities', {})
        
        # Parse and validate time formats
        if entities.get('start_time'):
            entities['start_time'] = self._normalize_time(entities['start_time'])
        
        if entities.get('end_time'):
            entities['end_time'] = self._normalize_time(entities['end_time'])
        
        # Parse date with dateparser for better understanding
        if entities.get('date'):
            try:
                # Use current date as reference for relative dates
                parsed_date = dateparser.parse(
                    entities['date'],
                    settings={
                        'RELATIVE_BASE': datetime.now(),
                        'PREFER_DATES_FROM': 'future'
                    }
                )
                if parsed_date:
                    entities['date'] = parsed_date.strftime('%Y-%m-%d')
                    logger.info(f"Parsed date '{entities['date']}' from original: '{entities.get('date')}'")
            except Exception as e:
                logger.warning(f"Failed to parse date '{entities.get('date')}': {e}")
                pass
        
        # Ensure attendees is a list
        if entities.get('attendees') and isinstance(entities['attendees'], str):
            # Try to extract emails from string
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, entities['attendees'])
            entities['attendees'] = emails
        
        # Convert duration to integer
        if entities.get('duration'):
            try:
                entities['duration'] = int(entities['duration'])
            except (ValueError, TypeError):
                entities['duration'] = None
        
        return result
    
    def _normalize_time(self, time_str: str) -> str:
        """Normalize time string to HH:MM format"""
        if not time_str:
            return time_str
        
        try:
            # Handle already formatted time
            if re.match(r'^\d{2}:\d{2}$', time_str):
                return time_str
            
            # Parse various time formats
            parsed_time = dateparser.parse(time_str, settings={'PREFER_DATES_FROM': 'future'})
            if parsed_time:
                return parsed_time.strftime('%H:%M')
            
            # Fallback for simple formats like "7pm", "19:00", etc.
            time_clean = time_str.lower().strip()
            
            # Handle pm/am
            if 'pm' in time_clean:
                hour = int(time_clean.replace('pm', '').strip())
                if hour != 12:
                    hour += 12
                return f"{hour:02d}:00"
            elif 'am' in time_clean:
                hour = int(time_clean.replace('am', '').strip())
                if hour == 12:
                    hour = 0
                return f"{hour:02d}:00"
            
            # Handle 24-hour format
            if ':' in time_clean:
                return time_clean
            
            # Default fallback
            return time_str
            
        except Exception as e:
            logger.warning(f"Failed to normalize time '{time_str}': {e}")
            return time_str
    
    def _fallback_parse(self, message: str) -> Dict[str, Any]:
        """Fallback parsing using simple rules"""
        message_lower = message.lower()
        
        # Simple intent detection
        intent = "unclear"
        if any(word in message_lower for word in ['create', 'schedule', 'book', 'add', 'set up']):
            intent = "create_event"
        elif any(word in message_lower for word in ['update', 'change', 'modify', 'edit', 'add to', 'include']):
            intent = "update_event"
        elif any(word in message_lower for word in ['delete', 'cancel', 'remove']):
            intent = "delete_event"
        elif any(word in message_lower for word in ['list', 'show', 'what', 'events']):
            intent = "list_events"
        elif any(word in message_lower for word in ['find', 'search', 'look for']):
            intent = "search_events"
        
        # Extract emails
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        attendees = re.findall(email_pattern, message)
        
        # For delete/update operations, try to extract event name
        event_query = None
        title = None
        if intent in ["delete_event", "update_event"]:
            # Look for quoted text or capitalized words that might be event names
            quoted_match = re.search(r'"([^"]+)"', message)
            if quoted_match:
                title = quoted_match.group(1)
                event_query = title
            else:
                # Look for patterns like "update the X meeting" or "change X"
                pattern_match = re.search(r'(?:update|change|modify|edit|delete|cancel|remove)(?:\s+the)?\s+([A-Z][^,\s]*(?:\s+[A-Z][^,\s]*)*)', message, re.IGNORECASE)
                if pattern_match:
                    raw_title = pattern_match.group(1)
                    # Remove common descriptive words
                    descriptive_words = {'meeting', 'event', 'call', 'session', 'appointment', 'conference'}
                    title_words = raw_title.split()
                    filtered_words = [word for word in title_words if word.lower() not in descriptive_words]
                    
                    if filtered_words:
                        title = ' '.join(filtered_words)
                        event_query = title
                    else:
                        title = raw_title
                        event_query = title
                elif intent == "update_event":
                    # For updates, look for common meeting words
                    descriptive_words = {'meeting', 'event', 'call', 'session', 'appointment', 'conference'}
                    for word in ['meeting', 'call', 'appointment', 'session']:
                        if word in message_lower:
                            # Find context around the meeting word
                            context_match = re.search(rf'(\w+\s+)*{word}(?:\s+\w+)*', message, re.IGNORECASE)
                            if context_match:
                                raw_context = context_match.group().strip()
                                # Remove the descriptive word itself
                                context_words = raw_context.split()
                                filtered_context = [w for w in context_words if w.lower() not in descriptive_words]
                                if filtered_context:
                                    event_query = ' '.join(filtered_context)
                                else:
                                    event_query = raw_context
                                break
                else:
                    # Use the whole message as query for searching
                    event_query = message
        elif intent == "search_events":
            event_query = message
        
        missing = []
        follow_up = None
        confidence = 30
        
        if intent == "delete_event":
            if not title and not event_query:
                missing = ["event identification"]
                follow_up = "Which event would you like to delete? Please provide the event name, date, or time."
            else:
                confidence = 60  # Higher confidence if we found some identifying info
        elif intent == "update_event":
            if not title and not event_query and not attendees:
                missing = ["event identification"]
                follow_up = "Which event would you like to update? Please provide the event name, date, or time."
            else:
                confidence = 60  # Higher confidence if we found some identifying info
        elif intent == "create_event":
            missing = ["title", "date", "start_time"]
            follow_up = "Could you provide more details about what you'd like to schedule?"
        
        return {
            "intent": intent,
            "entities": {
                "title": title,
                "date": None,
                "start_time": None,
                "end_time": None,
                "duration": None,
                "description": None,
                "location": None,
                "attendees": attendees,
                "timezone": None,
                "recurrence": None,
                "event_query": event_query
            },
            "confidence": confidence,
            "missing": missing,
            "follow_up_question": follow_up
        }
    
    def _fallback_response(self, intent_result: Dict[str, Any], calendar_result: Dict[str, Any] = None) -> str:
        """Fallback response generation"""
        if calendar_result and calendar_result.get('success'):
            message = calendar_result.get('message', 'Operation completed successfully!')
            # Format message for Telegram
            message = self._format_for_telegram(message, calendar_result)
            return message
        elif calendar_result and not calendar_result.get('success'):
            return f"Sorry, there was an error: {calendar_result.get('message', 'Unknown error')}"
        elif intent_result.get('follow_up_question'):
            return intent_result['follow_up_question']
        else:
            return "I'm not sure I understand. Could you please provide more details about what you'd like to do with your calendar?"
