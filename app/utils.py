"""
Utility functions for the AI Scheduler Agent
"""

import hashlib
import secrets
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import re

logger = logging.getLogger(__name__)


def generate_session_id() -> str:
    """Generate a unique session ID"""
    return secrets.token_urlsafe(32)


def hash_password(password: str) -> str:
    """Hash a password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against its hash"""
    return hash_password(password) == hashed


def sanitize_filename(filename: str) -> str:
    """Sanitize a filename by removing invalid characters"""
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    # Replace spaces with underscores
    filename = filename.replace(' ', '_')
    # Limit length
    return filename[:255]


def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format a datetime object as a string"""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.strftime(format_str)


def parse_email_list(email_string: str) -> List[str]:
    """Parse a string containing multiple email addresses"""
    # Email regex pattern
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, email_string)
    return list(set(emails))  # Remove duplicates


def validate_email(email: str) -> bool:
    """Validate an email address format"""
    pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'
    return re.match(pattern, email) is not None


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to a maximum length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def safe_json_loads(json_string: str, default: Any = None) -> Any:
    """Safely parse JSON string with fallback"""
    try:
        return json.loads(json_string)
    except (json.JSONDecodeError, TypeError):
        return default


def safe_json_dumps(obj: Any, default: str = "{}") -> str:
    """Safely serialize object to JSON with fallback"""
    try:
        return json.dumps(obj, default=str)
    except (TypeError, ValueError):
        return default


def extract_time_from_text(text: str) -> Optional[str]:
    """Extract time information from text"""
    # Simple time patterns
    time_patterns = [
        r'\b(\d{1,2}):(\d{2})\s*(AM|PM|am|pm)?\b',
        r'\b(\d{1,2})\s*(AM|PM|am|pm)\b',
        r'\b(\d{1,2}):(\d{2})\b'
    ]
    
    for pattern in time_patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)
    
    return None


def extract_date_from_text(text: str) -> Optional[str]:
    """Extract date information from text"""
    # Simple date patterns
    date_patterns = [
        r'\b(\d{4})-(\d{1,2})-(\d{1,2})\b',  # YYYY-MM-DD
        r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b',  # MM/DD/YYYY
        r'\b(\d{1,2})-(\d{1,2})-(\d{4})\b',  # MM-DD-YYYY
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)
    
    return None


def clean_text(text: str) -> str:
    """Clean text by removing extra whitespace and special characters"""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove leading/trailing whitespace
    text = text.strip()
    return text


def mask_sensitive_data(data: str, chars_to_show: int = 4) -> str:
    """Mask sensitive data, showing only the last few characters"""
    if len(data) <= chars_to_show:
        return '*' * len(data)
    
    visible_part = data[-chars_to_show:]
    masked_part = '*' * (len(data) - chars_to_show)
    return masked_part + visible_part


def get_user_timezone() -> str:
    """Get user's timezone (placeholder - would integrate with user preferences)"""
    return "UTC"


def format_event_duration(start_time: datetime, end_time: datetime) -> str:
    """Format event duration as human-readable string"""
    duration = end_time - start_time
    total_minutes = int(duration.total_seconds() / 60)
    
    if total_minutes < 60:
        return f"{total_minutes} minutes"
    else:
        hours = total_minutes // 60
        minutes = total_minutes % 60
        if minutes == 0:
            return f"{hours} hour{'s' if hours != 1 else ''}"
        else:
            return f"{hours} hour{'s' if hours != 1 else ''} {minutes} minutes"


def is_business_hours(dt: datetime) -> bool:
    """Check if datetime falls within business hours (9 AM - 5 PM, Mon-Fri)"""
    # Assuming UTC timezone for simplicity
    if dt.weekday() >= 5:  # Saturday = 5, Sunday = 6
        return False
    
    hour = dt.hour
    return 9 <= hour < 17  # 9 AM to 5 PM


def get_next_business_day(dt: datetime) -> datetime:
    """Get the next business day"""
    next_day = dt
    while next_day.weekday() >= 5:  # Skip weekends
        next_day = next_day.replace(day=next_day.day + 1)
    return next_day


# Telegram formatting utilities
def format_event_for_telegram(event: Dict[str, Any]) -> str:
    """Format a single event for Telegram display with proper markdown"""
    if not event:
        return ""
    
    # Format title with bold (Telegram uses single asterisks)
    title = event.get('title', 'Untitled Event')
    formatted_text = f"*{title}*"
    
    # Add time/date info
    if event.get('start'):
        formatted_text += f" at {event['start']}"
    
    # Add location if available
    if event.get('location'):
        formatted_text += f"\n    📍 Location: {event['location']}"
    
    return formatted_text


def format_events_list_for_telegram(events: List[Dict[str, Any]], prefix: str = "•") -> str:
    """Format a list of events for Telegram display"""
    if not events:
        return ""
    
    formatted_events = []
    for i, event in enumerate(events, 1):
        if prefix == "•":
            event_text = f"• *{event.get('title', 'Untitled Event')}*"
        else:
            event_text = f"{i}. *{event.get('title', 'Untitled Event')}*"
        
        if event.get('start'):
            event_text += f"\n    📅 {event['start']}"
        
        if event.get('location'):
            event_text += f"\n    📍 {event['location']}"
        
        formatted_events.append(event_text)
    
    return "\n\n".join(formatted_events)


def format_telegram_message(text: str) -> str:
    """Format text for proper Telegram markdown display"""
    if not text:
        return text
    
    # Convert ** to * for Telegram bold formatting first
    text = re.sub(r'\*\*(.*?)\*\*', r'*\1*', text)
    
    # Fix broken View Event links - handle cases where link is malformed
    # Remove patterns like "View Event)" (closing paren without opening bracket/paren)
    text = re.sub(r'View Event\)', '', text)
    
    # Remove incomplete link patterns like "[View Event](" without closing paren
    text = re.sub(r'\[View Event\]\($', '', text)
    
    # Remove empty link patterns like "[View Event]()"
    text = re.sub(r'\[View Event\]\(\s*\)', 'View Event', text)
    
    # Fix link formatting - ensure View Event links are properly formatted
    text = re.sub(r'\[View Event\]\(([^)]+)\)', r'[View Event](\1)', text)
    
    # Ensure proper markdown link formatting
    def fix_links(match):
        link_text = match.group(1)
        url = match.group(2) if len(match.groups()) > 1 else ""
        # Only return as link if URL looks valid
        if url and url.strip() and url.startswith(('http://', 'https://', 'tg://')):
            return f'[{link_text}]({url.strip()})'
        else:
            # Just return the text if it's not a valid link
            return link_text
    
    # Handle all link patterns, including potentially malformed ones
    text = re.sub(r'\[(.*?)\]\(([^)]*)\)', fix_links, text)
    
    # Clean up any trailing spaces
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def validate_telegram_markdown(text: str) -> bool:
    """Validate if text contains valid Telegram markdown"""
    if not text:
        return True
    
    try:
        # Check for balanced asterisks (bold) - only count non-escaped ones
        asterisks = []
        i = 0
        while i < len(text):
            if text[i] == '*' and (i == 0 or text[i-1] != '\\'):
                asterisks.append(i)
            i += 1
        
        if len(asterisks) % 2 != 0:
            return False
        
        # Check for balanced underscores (italic) - only count non-escaped ones
        underscores = []
        i = 0
        while i < len(text):
            if text[i] == '_' and (i == 0 or text[i-1] != '\\'):
                underscores.append(i)
            i += 1
        
        if len(underscores) % 2 != 0:
            return False
        
        # Check for balanced backticks (code) - only count non-escaped ones
        backticks = []
        i = 0
        while i < len(text):
            if text[i] == '`' and (i == 0 or text[i-1] != '\\'):
                backticks.append(i)
            i += 1
        
        if len(backticks) % 2 != 0:
            return False
        
        # Check for balanced square brackets in links - only count non-escaped ones
        open_brackets = []
        close_brackets = []
        i = 0
        while i < len(text):
            if text[i] == '[' and (i == 0 or text[i-1] != '\\'):
                open_brackets.append(i)
            elif text[i] == ']' and (i == 0 or text[i-1] != '\\'):
                close_brackets.append(i)
            i += 1
        
        if len(open_brackets) != len(close_brackets):
            return False
        
        return True
    except:
        return False


def safe_format_telegram_message(text: str) -> str:
    """Safely format text for Telegram, with fallback to plain text if needed"""
    if not text:
        return text
    
    try:
        # First try simple formatting
        formatted_text = format_telegram_message(text)
        
        # Validate the formatted text
        if validate_telegram_markdown(formatted_text):
            return formatted_text
        else:
            # If validation fails, try to fix common issues
            logger.debug(f"Initial formatting failed validation for: {text[:100]}...")
            fixed_text = fix_markdown_issues(text)
            if validate_telegram_markdown(fixed_text):
                logger.debug("Fixed markdown issues successfully")
                return fixed_text
            else:
                # If still invalid, fall back to plain text
                logger.warning(f"Markdown validation failed, falling back to plain text for: {text[:100]}...")
                return strip_markdown(text)
    except Exception as e:
        # If any error occurs, fall back to plain text
        logger.warning(f"Error during safe formatting, falling back to plain text: {e}")
        return strip_markdown(text)


def fix_markdown_issues(text: str) -> str:
    """Fix common markdown issues that cause parsing errors"""
    if not text:
        return text
    
    # Convert ** to * for Telegram bold formatting
    text = re.sub(r'\*\*(.*?)\*\*', r'*\1*', text)
    
    # Escape problematic single asterisks that don't have pairs
    def escape_unmatched_asterisks(text):
        result = []
        asterisk_positions = []
        
        # Find all non-escaped asterisks
        for i, char in enumerate(text):
            if char == '*' and (i == 0 or text[i-1] != '\\'):
                asterisk_positions.append(i)
        
        # If odd number of asterisks, escape the last one
        if len(asterisk_positions) % 2 == 1:
            text = text[:asterisk_positions[-1]] + '\\*' + text[asterisk_positions[-1]+1:]
        
        return text
    
    text = escape_unmatched_asterisks(text)
    
    # Escape unmatched underscores
    def escape_unmatched_underscores(text):
        underscore_positions = []
        
        # Find all non-escaped underscores
        for i, char in enumerate(text):
            if char == '_' and (i == 0 or text[i-1] != '\\'):
                underscore_positions.append(i)
        
        # If odd number of underscores, escape the last one
        if len(underscore_positions) % 2 == 1:
            text = text[:underscore_positions[-1]] + '\\_' + text[underscore_positions[-1]+1:]
        
        return text
    
    text = escape_unmatched_underscores(text)
    
    # Fix links
    text = re.sub(r'\[View Event\]\(([^)]+)\)', r'[View Event](\1)', text)
    
    # Handle other links
    def fix_links(match):
        link_text = match.group(1)
        url = match.group(2)
        if url.startswith(('http://', 'https://', 'tg://')):
            return f'[{link_text}]({url})'
        else:
            return link_text
    
    text = re.sub(r'\[(.*?)\]\(([^)]+)\)', fix_links, text)
    
    return text


def strip_markdown(text: str) -> str:
    """Remove all markdown formatting from text"""
    if not text:
        return text
    
    # Remove bold formatting
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    
    # Remove italic formatting
    text = re.sub(r'_([^_]+)_', r'\1', text)
    
    # Remove code formatting
    text = re.sub(r'`([^`]+)`', r'\1', text)
    
    # Convert links to just the text
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    
    # Remove escape characters
    text = re.sub(r'\\(.)', r'\1', text)
    
    return text


def format_view_event_link(event_url: str) -> str:
    """Format a View Event link for Telegram"""
    if not event_url or not event_url.strip():
        return ""
    
    # Ensure the URL is properly formatted
    url = event_url.strip()
    if not url.startswith(('http://', 'https://')):
        return ""
    
    return f"🔗 [View Event]({url})"


def format_availability_response(events: List[Dict[str, Any]], date_display: str, time_display: str) -> str:
    """Format availability check response with proper Telegram formatting"""
    if not events:
        return f"✅ You're free {time_display} on {date_display}! No events scheduled."
    
    # Format the main message
    response = f"📅 You have {len(events)} event(s) {time_display} on {date_display}:\n\n"
    
    # Format each event
    for event in events:
        response += f"• *{event.get('title', 'Untitled Event')}*\n"
        if event.get('start'):
            response += f"    📅 {event['start']}\n"
        if event.get('location'):
            response += f"    📍 {event['location']}\n"
        response += "\n"
    
    return response.rstrip()


def format_event_creation_response(title: str, date_str: str, time_str: str, event_url: str = None) -> str:
    """Format event creation success response"""
    response = f"✅ Perfect! I've scheduled your *{title}* for {date_str} at {time_str}."
    
    if event_url:
        response += f"\n\n{format_view_event_link(event_url)}"
    
    return response


def format_conflict_message(proposed_title: str, conflicting_events: List[Dict[str, Any]]) -> str:
    """Format conflict detection message"""
    message = f"⚠️ *Time Conflict Detected!*\n\n"
    message += f"You want to schedule: *{proposed_title}*\n\n"
    message += f"But you already have {len(conflicting_events)} conflicting event(s):\n"
    
    for i, event in enumerate(conflicting_events, 1):
        message += f"\n{i}. *{event.get('title', 'Untitled Event')}*\n"
        if event.get('start') and event.get('end'):
            message += f"   Time: {event['start']} - {event['end']}\n"
        elif event.get('start'):
            message += f"   📅 {event['start']}\n"
        if event.get('location'):
            message += f"   📍 {event['location']}\n"
        if event.get('attendees'):
            attendees = event['attendees'] if isinstance(event['attendees'], list) else [event['attendees']]
            message += f"   👥 {', '.join(attendees)}\n"
    
    message += "\n*What would you like to do?*"
    
    return message
