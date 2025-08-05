"""
Telegram bot message and command handlers
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from sqlalchemy.orm import Session
import logging
from datetime import datetime, timedelta, timezone
import asyncio
import json
import dateparser
import pytz
import traceback
import re
from dateutil import parser

from app.database import get_db
from app.services import UserService, AuthService, CalendarService, LLMService, SessionService
from app.models import ChatMessage
from app.config import settings
from app.utils import format_availability_response, format_events_list_for_telegram, safe_format_telegram_message, format_view_event_link, format_conflict_message, format_event_creation_response, strip_markdown

logger = logging.getLogger(__name__)


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    
    welcome_message = f"""
Hello {user.first_name}! Welcome to AI Calendar Assistant.

I can help you manage your Google Calendar using natural language. Here's what I can do:

• Create calendar events
• Update existing events  
• Delete events
• List your upcoming events
• Search for specific events

To get started, you'll need to authenticate with Google Calendar. Use /auth to begin the authentication process.

You can then simply tell me what you want to do:
- "Schedule a meeting with John tomorrow at 3 PM"
- "Show me my events for next week"
- "Cancel the meeting on Friday"

Type /help for more information.
"""
    
    await update.message.reply_text(welcome_message)


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    help_message = """
🤖 AI Calendar Assistant Help

Commands:
/start - Start the bot and see welcome message
/help - Show this help message
/auth - Authenticate with Google Calendar

Natural Language Examples:
• "Schedule a team meeting tomorrow at 2 PM"
• "Add Jane (jane@example.com) to the meeting on Friday"
• "Move the meeting to next Tuesday at 3 PM"
• "Delete the call with Bob"
• "What do I have scheduled for next week?"
• "Find all meetings with John"

Features:
✅ Create events with title, time, date
✅ Add attendees by email
✅ Set event location and description
✅ Update existing events
✅ Delete events
✅ List upcoming events
✅ Search events
✅ Multi-turn conversations

Just type naturally and I'll understand what you want to do with your calendar!
"""
    
    await update.message.reply_text(help_message)


async def auth_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /auth command"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    
    # Get database session
    db_gen = get_db()
    db = next(db_gen)
    
    try:
        # Get or create user
        user_service = UserService(db)
        db_user = user_service.get_or_create_user(
            telegram_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name
        )
        
        # Check if already authenticated
        auth_service = AuthService(db)
        if auth_service.is_user_authenticated(db_user):
            await update.message.reply_text(
                "✅ You're already authenticated with Google Calendar! You can start scheduling events."
            )
            return
        
        # Generate auth URL
        auth_url = auth_service.get_authorization_url(db_user.id)
        
        # Create inline keyboard with auth button
        keyboard = [[InlineKeyboardButton("🔗 Authenticate with Google", url=auth_url)]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        message = """
🔐 Google Calendar Authentication

To use the calendar features, you need to authenticate with Google Calendar.

Click the button below to authorize this bot to access your Google Calendar. You'll be redirected to Google's secure authentication page.

After authentication, come back here and you'll be ready to start managing your calendar!
"""
        
        await update.message.reply_text(message, reply_markup=reply_markup)
        
    except Exception as e:
        logger.error(f"Error in auth handler: {e}")
        await update.message.reply_text(
            "❌ Sorry, there was an error setting up authentication. Please try again later."
        )
    finally:
        db.close()


def _fuzzy_match(query: str, text: str) -> bool:
    """Check if query fuzzy matches text"""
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


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all text messages"""
    user = update.effective_user
    chat_id = update.effective_chat.id
    message_text = update.message.text
    
    # Get database session
    db_gen = get_db()
    db = next(db_gen)
    
    try:
        # Get or create user
        user_service = UserService(db)
        db_user = user_service.get_or_create_user(
            telegram_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name
        )
        
        # Check authentication
        auth_service = AuthService(db)
        if not auth_service.is_user_authenticated(db_user):
            keyboard = [[InlineKeyboardButton("🔗 Authenticate with Google", 
                                             url=auth_service.get_authorization_url(db_user.id))]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                "🔐 You need to authenticate with Google Calendar first. Click the button below:",
                reply_markup=reply_markup
            )
            return
        
        # Get or create session
        session_service = SessionService(db)
        session = session_service.get_or_create_session(db_user, chat_id)
        
        # Add user message to session
        session_service.add_message(session, "user", message_text, update.message.message_id)
        
        # Get conversation context
        context_messages = session_service.get_context_messages(session, limit=10)
        
        # Send typing indicator
        await update.message.reply_chat_action("typing")
        
        # Initialize services
        calendar_service = CalendarService(db)
        
        # Check for conflict resolution commands
        message_lower = message_text.lower().strip()
        force_create = message_lower.startswith('force ')
        
        # Check for reschedule command with new details
        is_reschedule_with_details = message_lower.startswith('reschedule ') and ('to ' in message_lower or 'at ' in message_lower)
        
        # Check if user is selecting a suggested time slot (just a number)
        is_time_selection = message_text.strip() in ['1', '2', '3']
        
        if message_lower in ['override', 'cancel', 'reschedule'] and not is_reschedule_with_details:
            # Simple conflict resolution commands
            recent_messages = session_service.get_context_messages(session, limit=5)
            conflict_result = await handle_conflict_resolution(
                message_lower, recent_messages, calendar_service, db_user, session_service, session
            )
            if conflict_result:
                await update.message.reply_text(conflict_result['message'])
                session_service.add_message(session, "bot", conflict_result['message'])
                return
        
        # Handle time slot selection (user chose 1, 2, or 3)
        if is_time_selection:
            conflict_data = session_service.get_conflict_data(session)
            if conflict_data and 'proposed_event' in conflict_data:
                await handle_time_slot_selection(
                    update, context, db_user, calendar_service, session_service, session, 
                    int(message_text.strip()), conflict_data
                )
                return
        
        # If this is a reschedule with details, handle it specially
        if is_reschedule_with_details:
            # Check if there's pending conflict data (meaning we're rescheduling a pending event)
            conflict_data = session_service.get_conflict_data(session)
            if conflict_data and 'proposed_event' in conflict_data:
                # User is rescheduling the pending event from conflict - use the original event details
                proposed_event = conflict_data['proposed_event']
                
                # Extract the new time from the reschedule command
                reschedule_text = message_text[11:].strip()  # Remove "reschedule "
                
                # Smart extraction of just the time part
                proposed_title = proposed_event['title'].lower()
                reschedule_lower = reschedule_text.lower()
                
                # If the message contains the event title, extract everything after "to " or "at "
                if proposed_title in reschedule_lower:
                    if ' to ' in reschedule_lower:
                        time_part = reschedule_text.split(' to ', 1)[1]
                    elif ' at ' in reschedule_lower:
                        time_part = reschedule_text.split(' at ', 1)[1]
                    else:
                        time_part = reschedule_text
                else:
                    # If no title mentioned, assume the whole text after "reschedule" is the time
                    if ' to ' in reschedule_lower:
                        time_part = reschedule_text.split(' to ', 1)[1]
                    elif ' at ' in reschedule_lower:
                        time_part = reschedule_text.split(' at ', 1)[1]
                    else:
                        time_part = reschedule_text
                
                # Create a new message that includes the original event details with new time
                parse_message = f"Create {proposed_event['title']} {time_part}"
                if proposed_event.get('attendees'):
                    parse_message += f" with {', '.join(proposed_event['attendees'])}"
                if proposed_event.get('duration'):
                    parse_message += f" for {proposed_event['duration']} minutes"
                elif proposed_event.get('end_time'):
                    # Calculate duration from start and end times
                    start = datetime.fromisoformat(proposed_event['start_time'].replace('Z', '+00:00'))
                    end = datetime.fromisoformat(proposed_event['end_time'].replace('Z', '+00:00'))
                    duration_hours = (end - start).total_seconds() / 3600
                    parse_message += f" for {duration_hours} hours"
                
                logger.info(f"Built reschedule message from conflict data: {parse_message}")
                
                # Clear conflict data since we're creating with new time
                session_service.clear_conflict_data(session)
                
                # Mark this as a forced creation since we're rescheduling
                force_create = True
            else:
                # Normal reschedule of existing event
                parse_message = message_text
        else:
            # Check for other reschedule patterns when there's conflict data
            conflict_data = session_service.get_conflict_data(session)
            if conflict_data and 'proposed_event' in conflict_data:
                proposed_event = conflict_data['proposed_event']
                proposed_title = proposed_event['title'].lower()
                
                # Check various patterns that might indicate rescheduling the pending event
                message_contains_title = proposed_title in message_lower
                contains_time = any(word in message_lower for word in ['at ', 'pm', 'am', ':', 'today', 'tomorrow', 'for ', 'from ', 'to '])
                contains_schedule_word = any(word in message_lower for word in ['schedule', 'create', 'book', 'set', 'plan'])
                
                # Enhanced pattern detection
                # Pattern 1: Message contains the event title and time
                # Pattern 2: Message is short and contains time words (likely just specifying new time)
                # Pattern 3: Message contains schedule words and time
                should_reschedule = (contains_time and message_contains_title) or \
                                  (contains_time and len(message_lower.split()) <= 5) or \
                                  (contains_time and contains_schedule_word and len(message_lower) < 50)
                
                if should_reschedule:
                    # This looks like a reschedule request for the pending event
                    logger.info(f"Detected reschedule pattern for pending event: {message_text}")
                    
                    # Build the complete event creation message
                    if message_contains_title:
                        # If the message contains the title, use it as is but ensure it's a create command
                        if not message_lower.startswith('create'):
                            parse_message = f"Create {message_text}"
                        else:
                            parse_message = message_text
                    else:
                        # If no title, assume they're just specifying the new time
                        parse_message = f"Create {proposed_event['title']} {message_text}"
                    
                    # Add original event details
                    if proposed_event.get('attendees'):
                        parse_message += f" with {', '.join(proposed_event['attendees'])}"
                    if proposed_event.get('description'):
                        parse_message += f" description: {proposed_event['description']}"
                    if proposed_event.get('location'):
                        parse_message += f" location: {proposed_event['location']}"
                    if proposed_event.get('duration'):
                        parse_message += f" for {proposed_event['duration']} minutes"
                    elif proposed_event.get('end_time'):
                        start = datetime.fromisoformat(proposed_event['start_time'].replace('Z', '+00:00'))
                        end = datetime.fromisoformat(proposed_event['end_time'].replace('Z', '+00:00'))
                        duration_hours = (end - start).total_seconds() / 3600
                        parse_message += f" for {duration_hours} hours"
                    
                    logger.info(f"Built reschedule message: {parse_message}")
                    
                    # Clear conflict data and mark as forced creation
                    session_service.clear_conflict_data(session)
                    force_create = True
                else:
                    parse_message = message_text
            else:
                parse_message = message_text
        
        # Handle force creation
        if force_create and not is_reschedule_with_details and not parse_message.startswith("Create"):
            # Remove "force" prefix if present for parsing
            parse_message = message_text[6:]
        elif not is_reschedule_with_details and not parse_message.startswith("Create"):
            parse_message = message_text
        
        # Initialize LLM service
        llm_service = LLMService()
        intent_result = llm_service.parse_calendar_intent(parse_message, context_messages)
        
        # Add original message for handlers to use
        intent_result['original_message'] = message_text
        intent_result['force_create'] = force_create
        
        # Process calendar action based on intent
        calendar_result = None
        
        if intent_result['intent'] == 'create_event':
            calendar_result = await handle_create_event(calendar_service, db_user, intent_result, llm_service, session_service, session)
        elif intent_result['intent'] == 'update_event':
            calendar_result = await handle_update_event(calendar_service, db_user, intent_result, llm_service)
        elif intent_result['intent'] == 'delete_event':
            calendar_result = await handle_delete_event(calendar_service, db_user, intent_result, llm_service)
        elif intent_result['intent'] == 'list_events':
            calendar_result = await handle_list_events(calendar_service, db_user, intent_result)
        elif intent_result['intent'] == 'search_events':
            calendar_result = await handle_search_events(calendar_service, db_user, intent_result)
        elif intent_result['intent'] == 'get_availability':
            calendar_result = await handle_get_availability(calendar_service, db_user, intent_result)
        elif intent_result['intent'] == 'add_meet_link':
            calendar_result = await handle_add_meet_link(calendar_service, db_user, intent_result, llm_service)
        elif intent_result['intent'] == 'add_meet_link':
            calendar_result = await handle_add_meet_link(calendar_service, db_user, intent_result, llm_service)
        
        # Generate response
        if calendar_result and calendar_result.get('type') == 'conflict_options':
            # For conflicts, use the message directly from the conflict handler
            response_text = calendar_result['message']
        else:
            response_text = llm_service.generate_response(intent_result, calendar_result)
        
        # Add entities to message record
        message_record = session_service.db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id,
            ChatMessage.telegram_message_id == update.message.message_id
        ).first()
        
        if message_record:
            message_record.intent = intent_result['intent']
            message_record.entities = json.dumps(intent_result.get('entities', {}))
            session_service.db.commit()
        
        # Send response with potential inline keyboard for conflicts
        reply_markup = None
        if calendar_result and calendar_result.get('reply_markup'):
            reply_markup = calendar_result['reply_markup']
        
        # Format the response for Telegram with safe formatting
        response_text = safe_format_telegram_message(response_text)
        
        try:
            if reply_markup:
                await update.message.reply_text(response_text, reply_markup=reply_markup, parse_mode='Markdown')
            else:
                await update.message.reply_text(response_text, parse_mode='Markdown')
        except Exception as markdown_error:
            # If markdown parsing fails, fall back to plain text
            logger.warning(f"Markdown parsing failed, falling back to plain text: {markdown_error}")
            # Remove markdown formatting for plain text
            plain_text = strip_markdown(response_text)
            
            if reply_markup:
                await update.message.reply_text(plain_text, reply_markup=reply_markup)
            else:
                await update.message.reply_text(plain_text)
        
        # Add bot response to session
        session_service.add_message(session, "bot", response_text)
        
    except Exception as e:
        logger.error(f"Error handling message: {e}")
        logger.error(f"Full traceback: {traceback.format_exc()}")
        await update.message.reply_text(
            "❌ Sorry, I encountered an error while processing your request. Please try again."
        )
    finally:
        db.close()


async def handle_create_event(calendar_service, user, intent_result, llm_service, session_service, session):
    """Handle event creation"""
    entities = intent_result.get('entities', {})
    
    # Check if we have required information
    missing = intent_result.get('missing', [])
    if missing:
        return {
            'success': False,
            'message': f"I need more information: {', '.join(missing)}"
        }
    
    # Parse date and time
    try:
        date_str = entities.get('date')
        start_time_str = entities.get('start_time')
        end_time_str = entities.get('end_time')
        duration = entities.get('duration')
        
        if not date_str or not start_time_str:
            return {
                'success': False,
                'message': "Please specify the date and time for the event."
            }
        
        # Parse date with better context awareness
        # First try to parse the full date string with dateparser for better relative date handling
        parsed_date = dateparser.parse(
            date_str,
            settings={
                'RELATIVE_BASE': datetime.now(),
                'PREFER_DATES_FROM': 'future'
            }
        )
        
        if parsed_date:
            # Use the parsed date and combine with time
            date_str = parsed_date.strftime('%Y-%m-%d')
        
        # Combine date and time
        start_datetime = parser.parse(f"{date_str} {start_time_str}")
        
        # Make timezone-aware for GST (UTC+4)
        import pytz
        gst_tz = pytz.timezone('Asia/Dubai')  # Dubai is in GST
        if start_datetime.tzinfo is None:
            start_datetime = gst_tz.localize(start_datetime)
        
        if end_time_str:
            end_datetime = parser.parse(f"{date_str} {end_time_str}")
            if end_datetime.tzinfo is None:
                end_datetime = gst_tz.localize(end_datetime)
        elif duration:
            end_datetime = start_datetime + timedelta(minutes=duration)
        else:
            end_datetime = start_datetime + timedelta(hours=1)  # Default 1 hour
        
        # Create event
        force_create = intent_result.get('force_create', False)
        add_google_meet = entities.get('add_google_meet', False)
        
        if force_create:
            # Force creation without conflict checking
            result = calendar_service.create_event_force(
                user=user,
                title=entities.get('title', 'New Event'),
                start_time=start_datetime,
                end_time=end_datetime,
                description=entities.get('description'),
                location=entities.get('location'),
                attendees=entities.get('attendees', []),
                timezone_str="Asia/Dubai",
                add_google_meet=add_google_meet
            )
            if result['success']:
                result['message'] = f"⚠️ Event '{entities.get('title', 'New Event')}' created successfully (forced, ignoring conflicts). {result.get('message', '')}"
        else:
            # Normal creation with conflict checking
            result = calendar_service.create_event(
                user=user,
                title=entities.get('title', 'New Event'),
                start_time=start_datetime,
                end_time=end_datetime,
                description=entities.get('description'),
                location=entities.get('location'),
                attendees=entities.get('attendees', []),
                timezone_str="Asia/Dubai",
                add_google_meet=add_google_meet
            )
        
        # Handle conflicts
        if not result['success'] and result.get('type') == 'conflict':
            # Store conflict data in session for later use
            session_service.store_conflict_data(session, result)
            conflict_response = await handle_conflict_response(result)
            return conflict_response
        
        return result
        
    except Exception as e:
        logger.error(f"Error creating event: {e}")
        return {
            'success': False,
            'message': "I couldn't parse the date and time. Please try again with a clearer format."
        }

async def handle_conflict_response(conflict_result):
    """Handle conflict detection response"""
    conflicts = conflict_result['conflicts']
    proposed = conflict_result['proposed_event']
    
    conflict_msg = format_conflict_message(proposed['title'], conflicts)
    
    # Create inline keyboard with buttons
    keyboard = [
        [InlineKeyboardButton("🔄 Reschedule", callback_data="conflict_reschedule")],
        [InlineKeyboardButton("⚠️ Create Anyway", callback_data="conflict_override")],
        [InlineKeyboardButton("❌ Cancel", callback_data="conflict_cancel")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    return {
        'success': False,
        'message': conflict_msg,
        'type': 'conflict_options',
        'conflict_data': conflict_result,
        'pending_event': proposed,  # Store the event details for later use
        'reply_markup': reply_markup  # Add the keyboard markup
    }

async def handle_time_slot_selection(update, context, user, calendar_service, session_service, session, slot_number, conflict_data):
    """Handle when user selects a suggested time slot by number"""
    try:
        proposed_event = conflict_data['proposed_event']
        
        # Find available slots again
        available_slots = await find_available_time_slots(calendar_service, user, proposed_event)
        
        if not available_slots or slot_number > len(available_slots):
            await update.message.reply_text("❌ Invalid selection. Please try again or specify a time.")
            return
        
        selected_slot = available_slots[slot_number - 1]
        
        # Create the event with the selected time
        result = calendar_service.create_event_force(  # Use force since we already checked conflicts
            user=user,
            title=proposed_event['title'],
            start_time=selected_slot['start_time'],
            end_time=selected_slot['end_time'],
            description=proposed_event.get('description'),
            location=proposed_event.get('location'),
            attendees=proposed_event.get('attendees', []),
            timezone_str="Asia/Dubai"
        )
        
        if result['success']:
            # Clear conflict data
            session_service.clear_conflict_data(session)
            
            # Format response
            time_str = selected_slot['start_time_gst'].strftime('%I:%M %p').lower()
            date_str = selected_slot['start_time_gst'].strftime('%A, %B %d')
            
            response_msg = format_event_creation_response(
                proposed_event['title'], 
                date_str, 
                time_str, 
                result.get('event_url')
            )
            
            if proposed_event.get('attendees'):
                response_msg += f"\n👥 Attendees: {', '.join(proposed_event['attendees'])}"
            
            await update.message.reply_text(response_msg, parse_mode='Markdown')
            session_service.add_message(session, "bot", response_msg)
        else:
            await update.message.reply_text(f"❌ Sorry, I couldn't create the event: {result.get('message', 'Unknown error')}")
            
    except Exception as e:
        logger.error(f"Error handling time slot selection: {e}")
        await update.message.reply_text("❌ Sorry, there was an error processing your selection. Please try again.")


async def find_available_time_slots(calendar_service, user, proposed_event):
    """Find available time slots for rescheduling"""
    try:
        from datetime import datetime, timedelta
        import pytz
        
        # Parse the proposed event details
        original_start = datetime.fromisoformat(proposed_event['start_time'].replace('Z', '+00:00'))
        original_end = datetime.fromisoformat(proposed_event['end_time'].replace('Z', '+00:00'))
        duration = original_end - original_start
        
        # Convert to GST for easier time suggestions
        gst_tz = pytz.timezone('Asia/Dubai')
        original_start_gst = original_start.astimezone(gst_tz)
        
        suggestions = []
        
        # Try different time slots after the original time
        base_date = original_start_gst.date()
        times_to_try = [
            (8, 0),  # 8am
            (9, 0),  # 9am
            (10, 0),  # 10am
            (11, 0),  # 11am
            (13, 0),  # 1pm
            (20, 0),  # 8pm
            (21, 0),  # 9pm
            (22, 0),  # 10pm
            (12, 0),  # 12pm
            (13, 0),  # 1pm
            (14, 0),  # 2pm
            (15, 0),  # 3pm
            (16, 0),  # 4pm
            (17, 0),  # 5pm
            (18, 0),  # 6pm
            (19, 0),  # 7pm
            (20, 30), # 8:30pm
            (21, 30), # 9:30pm
            (22, 30)  # 10:30pm
        ]
        
        for hour, minute in times_to_try:
            # Create potential start time
            potential_start = gst_tz.localize(datetime.combine(base_date, datetime.min.time().replace(hour=hour, minute=minute)))
            potential_end = potential_start + duration
            
            # Convert to UTC for checking conflicts
            potential_start_utc = potential_start.astimezone(pytz.UTC)
            potential_end_utc = potential_end.astimezone(pytz.UTC)
            
            # Check for conflicts
            conflicts = calendar_service.check_conflicts(user, potential_start_utc, potential_end_utc)
            
            if not conflicts.get('has_conflicts'):
                # Format the suggestion nicely
                time_str = potential_start.strftime('%I:%M %p').lower().replace(' 0', ' ')
                suggestion_text = f"Today at {time_str} ({potential_start.strftime('%H:%M')} - {potential_end.strftime('%H:%M')})"
                
                suggestions.append({
                    'start_time': potential_start_utc,
                    'end_time': potential_end_utc,
                    'suggestion': suggestion_text,
                    'start_time_gst': potential_start,
                    'end_time_gst': potential_end
                })
                
                if len(suggestions) >= 3:  # Stop after finding 3 good options
                    break
        
        # If we couldn't find slots today, try tomorrow
        if len(suggestions) < 3:
            tomorrow = base_date + timedelta(days=1)
            for hour, minute in times_to_try:
                if len(suggestions) >= 3:
                    break
                    
                potential_start = gst_tz.localize(datetime.combine(tomorrow, datetime.min.time().replace(hour=hour, minute=minute)))
                potential_end = potential_start + duration
                
                potential_start_utc = potential_start.astimezone(pytz.UTC)
                potential_end_utc = potential_end.astimezone(pytz.UTC)
                
                conflicts = calendar_service.check_conflicts(user, potential_start_utc, potential_end_utc)
                
                if not conflicts.get('has_conflicts'):
                    time_str = potential_start.strftime('%I:%M %p').lower().replace(' 0', ' ')
                    suggestion_text = f"Tomorrow at {time_str} ({potential_start.strftime('%H:%M')} - {potential_end.strftime('%H:%M')})"
                    
                    suggestions.append({
                        'start_time': potential_start_utc,
                        'end_time': potential_end_utc,
                        'suggestion': suggestion_text,
                        'start_time_gst': potential_start,
                        'end_time_gst': potential_end
                    })
        
        return suggestions
        
    except Exception as e:
        logger.error(f"Error finding available time slots: {e}")
        return []


async def handle_conflict_resolution(action, recent_messages, calendar_service, user, session_service, session):
    """Handle user's conflict resolution choice"""
    try:
        logger.info(f"Starting conflict resolution for action: {action}")
        
        # Get stored conflict data
        conflict_data = session_service.get_conflict_data(session)
        logger.info(f"Retrieved conflict data: {conflict_data is not None}")
        
        if action == 'cancel':
            logger.info("Processing cancel action")
            # Clear the conflict data
            session_service.clear_conflict_data(session)
            return {
                'success': True,
                'message': "✅ Event creation cancelled. No changes were made to your calendar."
            }
        elif action == 'reschedule':
            logger.info("Processing reschedule action")
            if conflict_data and 'proposed_event' in conflict_data:
                proposed = conflict_data['proposed_event']
                
                # Try to find available time slots automatically
                available_slots = await find_available_time_slots(calendar_service, user, proposed)
                
                if available_slots:
                    message = f"📅 I found some available times for your **{proposed['title']}** event:\n\n"
                    for i, slot in enumerate(available_slots[:3], 1):  # Show top 3 suggestions
                        message += f"{i}. {slot['suggestion']}\n"
                    
                    message += f"\nYou can:\n"
                    message += f"• Say a number (1, 2, or 3) to select one of these times\n"
                    message += f"• Or specify your own time: 'Reschedule {proposed['title']} to 8pm today'\n"
                    message += f"• Or specify: '{proposed['title']} at 9pm instead'\n\n"
                    message += f"Original details: {proposed['title']}"
                    if proposed.get('attendees'):
                        message += f" with {', '.join(proposed.get('attendees', []))}"
                else:
                    message = f"📅 Please tell me a different time for your **{proposed['title']}** event.\n\n"
                    message += f"You can say something like:\n"
                    message += f"• 'Reschedule {proposed['title']} to 8pm today'\n"
                    message += f"• 'Reschedule {proposed['title']} to tomorrow at 2pm'\n"
                    message += f"• '{proposed['title']} at 9pm instead'\n\n"
                    message += f"Original details: {proposed['title']}"
                    if proposed.get('attendees'):
                        message += f" with {', '.join(proposed.get('attendees', []))}"
                
                logger.info("Returning reschedule message")
                return {
                    'success': True,
                    'message': message
                }
            else:
                logger.warning("No conflict data found for reschedule")
                return {
                    'success': True,
                    'message': "📅 Please tell me what event you'd like to reschedule and the new time."
                }
        elif action == 'override':
            logger.info("Processing override action")
            if conflict_data and 'proposed_event' in conflict_data:
                proposed = conflict_data['proposed_event']
                logger.info(f"Creating event with force override: {proposed}")
                
                try:
                    # Parse the proposed event times
                    from datetime import datetime
                    import pytz
                    
                    start_time = datetime.fromisoformat(proposed['start_time'].replace('Z', '+00:00'))
                    end_time = datetime.fromisoformat(proposed['end_time'].replace('Z', '+00:00'))
                    
                    # Create the event with force override
                    result = calendar_service.create_event_force(
                        user=user,
                        title=proposed['title'],
                        start_time=start_time,
                        end_time=end_time,
                        description=proposed.get('description'),
                        location=proposed.get('location'),
                        attendees=proposed.get('attendees', []),
                        timezone_str="Asia/Dubai"
                    )
                    
                    if result['success']:
                        # Clear conflict data since we've created the event
                        session_service.clear_conflict_data(session)
                        
                        message = f"✅ Event *{proposed['title']}* created successfully despite conflicts!\n\n"
                        if proposed.get('attendees'):
                            message += f"👥 Attendees: {', '.join(proposed['attendees'])}\n"
                        message += f"⚠️ Note: This event overlaps with your existing events."
                        
                        if result.get('event_url'):
                            message += f"\n{format_view_event_link(result['event_url'])}"
                        
                        logger.info("Override event creation successful")
                        return {
                            'success': True,
                            'message': message
                        }
                    else:
                        logger.error(f"Failed to create override event: {result}")
                        return {
                            'success': False,
                            'message': f"❌ Failed to create the event: {result.get('message', 'Unknown error')}"
                        }
                        
                except Exception as e:
                    logger.error(f"Error during override event creation: {e}")
                    return {
                        'success': False,
                        'message': "❌ Failed to create the event. Please try again."
                    }
            else:
                logger.warning("No conflict data found for override")
                return {
                    'success': False,
                    'message': "❌ No pending event found to create. Please try creating the event again."
                }
        
        logger.warning(f"Unknown action: {action}")
        return None
        
    except Exception as e:
        logger.error(f"Error handling conflict resolution: {e}")
        logger.error(f"Full traceback: {traceback.format_exc()}")
        return {
            'success': False,
            'message': "❌ Error processing your choice. Please try again."
        }

async def handle_update_event(calendar_service, user, intent_result, llm_service):
    """Handle event updates"""
    entities = intent_result.get('entities', {})
    original_message = intent_result.get('original_message', '').lower()
    
    logger.info(f"Update event handler called with entities: {entities}")
    logger.info(f"Intent result: {intent_result}")
    logger.info(f"Original message: {original_message}")
    
    # Check if we have missing information
    if intent_result.get('missing') and intent_result.get('follow_up_question'):
        logger.info("Missing information detected, returning follow-up question")
        return {
            'success': False,
            'message': intent_result['follow_up_question']
        }
    
    try:
        # Detect if this is a reschedule operation (contains "from X to Y" pattern)
        is_reschedule = 'reschedule' in original_message or ('from ' in original_message and ' to ' in original_message)
        search_time = None
        new_time = None
        new_end_time = None  # Initialize this variable
        
        if is_reschedule:
            # For reschedule operations, try to extract both old and new times
            logger.info("Detected reschedule operation")
            
            # Look for "from X to Y" pattern
            import re
            from_to_pattern = r'from\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm))\s+to\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm))'
            match = re.search(from_to_pattern, original_message, re.IGNORECASE)
            
            if match:
                time1_str = match.group(1)
                time2_str = match.group(2)
                logger.info(f"Found time pattern: from {time1_str} to {time2_str}")
                
                # Parse times
                try:
                    from dateutil import parser as date_parser
                    time1_parsed = date_parser.parse(time1_str).time()
                    time2_parsed = date_parser.parse(time2_str).time()
                    
                    # The user wants to update a meeting's time FROM X TO Y
                    # This means: find the meeting currently scheduled at time X, and move it to time Y
                    # Example: "update the sales meeting time today from 5pm to 9pm"
                    # - Find: sales meeting currently at 5pm
                    # - Update: move it to 9pm
                    logger.info(f"Interpreting as move operation: find meeting at {time1_str}, move to {time2_str}")
                    search_time = time1_parsed.strftime('%H:%M')  # Find meeting at this time
                    new_time = time2_parsed.strftime('%H:%M')     # Move it to this time
                    new_end_time = None  # Keep original duration unless specified
                    
                    logger.info(f"Parsed times - search for: {search_time}, update start to: {new_time}, update end to: {new_end_time}")
                except Exception as e:
                    logger.error(f"Error parsing times from pattern: {e}")
            
            # If no pattern found, use the current start_time from entities to search
            # and look for new time indicators in the message
            if not search_time and entities.get('start_time'):
                # The LLM might have parsed the NEW time as start_time
                # Try to infer the old time from context or use a broader search
                new_time = entities['start_time']
                new_end_time = entities.get('end_time')  # Check if LLM also parsed end_time
                logger.info(f"No from/to pattern found, will search by event name and update to: {new_time}, end: {new_end_time}")
        
        # Strategy 1: If we have specific date/time, search events for that time period
        if entities.get('date') and (search_time or entities.get('start_time')):
            # Parse the date and time with GST timezone
            gst_tz = pytz.timezone('Asia/Dubai')  # GST = GMT+4
            event_date = datetime.strptime(entities['date'], '%Y-%m-%d')
            
            # Use search_time if available (for reschedule), otherwise use entities start_time
            time_to_search = search_time or entities['start_time']
            start_time = datetime.strptime(time_to_search, '%H:%M').time()
            
            # Create timezone-aware datetime for the specific time in GST
            event_datetime = gst_tz.localize(datetime.combine(event_date.date(), start_time))
            
            # Convert to UTC for API calls (Google Calendar API expects UTC)
            event_datetime_utc = event_datetime.astimezone(pytz.UTC)
            
            # For reschedule operations, search around the OLD time, not the new time
            if is_reschedule and not search_time:
                # If we couldn't extract the old time, search the whole day
                time_min = gst_tz.localize(event_date.replace(hour=0, minute=0, second=0)).astimezone(pytz.UTC)
                time_max = gst_tz.localize(event_date.replace(hour=23, minute=59, second=59)).astimezone(pytz.UTC)
                logger.info(f"Reschedule mode: Searching entire day for events to update")
            else:
                # Normal search with time window
                time_min = event_datetime_utc - timedelta(minutes=30)  # 30 min window
                time_max = event_datetime_utc + timedelta(minutes=180)  # 3 hour window
                logger.info(f"Searching for events to update between {time_min} and {time_max} UTC (user time: {event_datetime})")
            
            # List events in that time window
            result = calendar_service.list_events(
                user=user,
                time_min=time_min,
                time_max=time_max,
                max_results=20
            )
            
            logger.info(f"Calendar service result: {result}")
            
            if result['success'] and result['events']:
                logger.info(f"Found {len(result['events'])} events in time window. Events: {[e['title'] for e in result['events']]}")
            elif result['success']:
                logger.warning(f"No events found in time window {time_min} to {time_max}")
                
                # For reschedule operations, provide more helpful error message
                if is_reschedule:
                    search_time_display = search_time or entities.get('start_time', 'specified time')
                    # Convert search time to 12-hour format for display
                    try:
                        time_obj = datetime.strptime(search_time_display, '%H:%M').time()
                        time_12h = time_obj.strftime('%I:%M %p').lstrip('0')
                        return {
                            'success': False,
                            'message': f"I couldn't find any events around {time_12h} on {entities['date']}. Could you double-check the current time of the event? You can also try: 'List my events today' to see what's scheduled."
                        }
                    except:
                        return {
                            'success': False,
                            'message': f"I couldn't find any events at the specified time on {entities['date']}. Could you double-check the current time and date? You can also try: 'List my events today' to see what's scheduled."
                        }
                else:
                    return {
                        'success': False,
                        'message': f"I couldn't find any events around {entities['start_time']} on {entities['date']}. Could you double-check the time and date? You can also try: 'List my events today' to see what's scheduled."
                    }
            else:
                logger.error(f"Calendar service failed: {result}")
                return {
                    'success': False,
                    'message': f"I had trouble accessing your calendar: {result.get('message', 'Unknown error')}. Please try again."
                }
            
            if result['success'] and result['events']:
                logger.info(f"Found {len(result['events'])} events in time window. Events: {[e['title'] for e in result['events']]}")
                
                matching_events = []
                query_title = entities.get('title', '').lower() if entities.get('title') else ''
                event_query = entities.get('event_query', '').lower() if entities.get('event_query') else ''
                
                logger.info(f"Searching for events with title: '{query_title}' or query: '{event_query}'")
                
                for event in result['events']:
                    event_title = event.get('title', '').lower()
                    logger.info(f"Checking event: '{event['title']}' against query")
                    
                    # Match by title if provided (fuzzy matching)
                    if query_title and _fuzzy_match(query_title, event_title):
                        matching_events.append(event)
                        logger.info(f"Matched by title: '{event['title']}'")
                    elif event_query and _fuzzy_match(event_query, event_title):
                        matching_events.append(event)
                        logger.info(f"Matched by event_query: '{event['title']}'")
                    elif not query_title and not event_query:
                        # If no title specified, add all events in time window
                        matching_events.append(event)
                        logger.info(f"Added event (no specific query): '{event['title']}'")
                
                logger.info(f"Found {len(matching_events)} matching events")
                
                if len(matching_events) == 1:
                    # Perfect match - update the event
                    event_to_update = matching_events[0]
                    logger.info(f"Attempting to update event: '{event_to_update['title']}' with ID: {event_to_update['id']}")
                    
                    # Prepare update data
                    updates = {}
                    
                    # Handle attendees updates
                    if entities.get('attendees'):
                        # Get current attendees from the event
                        current_attendees = []
                        if event_to_update.get('attendees'):
                            # The calendar service already formats attendees as a list of emails
                            current_attendees = event_to_update['attendees']
                        
                        logger.info(f"Current attendees: {current_attendees}")
                        
                        # Add new attendees (merge with existing)
                        new_attendees = entities['attendees']
                        all_attendees = list(set(current_attendees + new_attendees))  # Remove duplicates
                        updates['attendees'] = all_attendees
                        logger.info(f"Updated attendees list: {all_attendees}")
                    
                    # Handle other updates
                    if entities.get('title') and entities.get('title') != event_to_update.get('title'):
                        updates['title'] = entities['title']
                    
                    if entities.get('description'):
                        updates['description'] = entities['description']
                    
                    if entities.get('location'):
                        updates['location'] = entities['location']
                    
                    # Handle time updates - key fix here!
                    message_lower = intent_result.get('original_message', '').lower()
                    time_change_keywords = ['change time', 'move to', 'reschedule', 'new time', 'different time', 'from ', ' to ']
                    should_update_time = any(keyword in message_lower for keyword in time_change_keywords)
                    
                    if should_update_time:
                        # Use new_time if we have it (from reschedule parsing), otherwise use entities
                        target_time = new_time or entities.get('start_time')
                        target_date = entities.get('date')
                        
                        if target_time and target_date:
                            logger.info(f"Updating event time to: {target_date} {target_time}")
                            
                            new_start = gst_tz.localize(datetime.combine(
                                datetime.strptime(target_date, '%Y-%m-%d').date(),
                                datetime.strptime(target_time, '%H:%M').time()
                            )).astimezone(pytz.UTC)
                            updates['start_time'] = new_start
                            
                            # Handle end time - prioritize explicit new_end_time over duration preservation
                            if 'new_end_time' in locals() and new_end_time:
                                # User specified both start and end times (e.g., "from 5pm to 9pm")
                                logger.info(f"User specified new end time: {new_end_time}")
                                new_end = gst_tz.localize(datetime.combine(
                                    datetime.strptime(target_date, '%Y-%m-%d').date(),
                                    datetime.strptime(new_end_time, '%H:%M').time()
                                )).astimezone(pytz.UTC)
                                updates['end_time'] = new_end
                                logger.info(f"Set explicit end time: {new_end}")
                            elif entities.get('end_time'):
                                # LLM parsed an end_time from the message
                                logger.info(f"LLM parsed end time: {entities['end_time']}")
                                new_end = gst_tz.localize(datetime.combine(
                                    datetime.strptime(target_date, '%Y-%m-%d').date(),
                                    datetime.strptime(entities['end_time'], '%H:%M').time()
                                )).astimezone(pytz.UTC)
                                updates['end_time'] = new_end
                                logger.info(f"Set LLM parsed end time: {new_end}")
                            elif event_to_update.get('end_datetime'):
                                # Preserve original duration if no new end time specified
                                try:
                                    original_start = datetime.fromisoformat(event_to_update['start_datetime'].replace('Z', '+00:00'))
                                    original_end = datetime.fromisoformat(event_to_update['end_datetime'].replace('Z', '+00:00'))
                                    duration = original_end - original_start
                                    new_end = new_start + duration
                                    updates['end_time'] = new_end
                                    logger.info(f"Preserved original duration: {new_end} (duration: {duration})")
                                except Exception as e:
                                    logger.warning(f"Could not parse original event times, using 1 hour duration: {e}")
                                    updates['end_time'] = new_start + timedelta(hours=1)
                            else:
                                # Default to 1 hour if we can't get original duration
                                updates['end_time'] = new_start + timedelta(hours=1)
                                logger.info("Using default 1 hour duration")
                                
                        elif entities.get('end_time') and target_date:
                            # If end time is also specified (fallback case)
                            new_end = gst_tz.localize(datetime.combine(
                                datetime.strptime(target_date, '%Y-%m-%d').date(),
                                datetime.strptime(entities['end_time'], '%H:%M').time()
                            )).astimezone(pytz.UTC)
                            updates['end_time'] = new_end
                    
                    if not updates:
                        return {
                            'success': False,
                            'message': "I didn't find any updates to make to the event. What would you like to change?"
                        }
                    
                    # Perform the update
                    update_result = calendar_service.update_event(user, event_to_update['id'], **updates)
                    logger.info(f"Update result: {update_result}")
                    
                    if update_result['success']:
                        # Create a descriptive message about what was updated
                        update_details = []
                        if 'attendees' in updates:
                            added_attendees = [email for email in updates['attendees'] if email not in event_to_update.get('attendees', [])]
                            if added_attendees:
                                update_details.append(f"added {', '.join(added_attendees)} as attendee(s)")
                        
                        if 'title' in updates:
                            update_details.append(f"changed title to '{updates['title']}'")
                        
                        if 'location' in updates:
                            update_details.append(f"set location to '{updates['location']}'")
                        
                        if 'start_time' in updates:
                            # Convert new time back to GST for display
                            new_time_gst = updates['start_time'].astimezone(gst_tz)
                            time_display = new_time_gst.strftime('%I:%M %p').lstrip('0')
                            update_details.append(f"rescheduled to {time_display}")
                        
                        update_summary = " and ".join(update_details) if update_details else "made updates"
                        
                        return {
                            'success': True,
                            'message': f"✅ Successfully updated '{event_to_update['title']}' - {update_summary}."
                        }
                    else:
                        # Return specific error from calendar service
                        error_message = update_result.get('message', 'Unknown error occurred')
                        error_details = update_result.get('error', '')
                        logger.error(f"Calendar service error: {error_message} | Details: {error_details}")
                        return {
                            'success': False,
                            'message': f"I couldn't update the '{event_to_update['title']}' event: {error_message}"
                        }
                        
                elif len(matching_events) > 1:
                    # Multiple matches - ask for clarification
                    events_text = "I found multiple events that could match:\n\n"
                    for i, event in enumerate(matching_events, 1):
                        events_text += f"{i}. *{event['title']}*\n"
                        events_text += f"   📅 {event['start']}\n\n"
                    
                    events_text += "Please be more specific about which event you'd like to update."
                    
                    return {
                        'success': False,
                        'message': events_text
                    }
                else:
                    # No matches found
                    search_criteria = []
                    if entities.get('title'):
                        search_criteria.append(f"title '{entities['title']}'")
                    if entities.get('event_query'):
                        search_criteria.append(f"event '{entities['event_query']}'")
                    if search_time:
                        try:
                            time_obj = datetime.strptime(search_time, '%H:%M').time()
                            time_12h = time_obj.strftime('%I:%M %p').lstrip('0')
                            search_criteria.append(f"time {time_12h}")
                        except:
                            search_criteria.append(f"time {search_time}")
                    elif entities.get('start_time'):
                        try:
                            time_obj = datetime.strptime(entities['start_time'], '%H:%M').time()
                            time_12h = time_obj.strftime('%I:%M %p').lstrip('0')
                            search_criteria.append(f"time {time_12h}")
                        except:
                            search_criteria.append(f"time {entities['start_time']}")
                    
                    criteria_text = " and ".join(search_criteria) if search_criteria else "your criteria"
                    return {
                        'success': False,
                        'message': f"I couldn't find any events matching {criteria_text} on {entities['date']}. You can try 'List my events today' to see what's scheduled."
                    }
        
        # Strategy 2: Search by event name/query only
        elif entities.get('event_query') or entities.get('title'):
            search_term = entities.get('event_query') or entities.get('title')
            
            # If we have a date, limit search to that day
            if entities.get('date'):
                gst_tz = pytz.timezone('Asia/Dubai')  # GST = GMT+4
                event_date = datetime.strptime(entities['date'], '%Y-%m-%d')
                time_min = gst_tz.localize(event_date.replace(hour=0, minute=0, second=0))
                time_max = gst_tz.localize(event_date.replace(hour=23, minute=59, second=59))
                
                # Convert to UTC for API calls
                time_min_utc = time_min.astimezone(pytz.UTC)
                time_max_utc = time_max.astimezone(pytz.UTC)
                
                logger.info(f"Searching for '{search_term}' on {entities['date']} (UTC: {time_min_utc} to {time_max_utc})")
                
                result = calendar_service.list_events(
                    user=user,
                    time_min=time_min_utc,
                    time_max=time_max_utc,
                    max_results=50
                )
            else:
                # Search all upcoming events
                logger.info(f"Searching for '{search_term}' in all upcoming events")
                result = calendar_service.search_events(user, search_term)
            
            if result['success'] and result['events']:
                matching_events = []
                search_lower = search_term.lower()
                
                for event in result['events']:
                    event_title = event.get('title', '').lower()
                    # Use fuzzy matching for better results  
                    if _fuzzy_match(search_lower, event_title):
                        matching_events.append(event)
                        logger.info(f"Fuzzy matched event: '{event['title']}' for query: '{search_term}'")
                
                if len(matching_events) == 1:
                    # Perfect match - prepare and execute update
                    event_to_update = matching_events[0]
                    logger.info(f"Attempting to update event (strategy 2): '{event_to_update['title']}' with ID: {event_to_update['id']}")
                    
                    # Prepare update data
                    updates = {}
                    
                    if entities.get('attendees'):
                        current_attendees = event_to_update.get('attendees', [])
                        new_attendees = entities['attendees']
                        all_attendees = list(set(current_attendees + new_attendees))
                        updates['attendees'] = all_attendees
                    
                    if entities.get('title') and entities.get('title') != event_to_update.get('title'):
                        updates['title'] = entities['title']
                    
                    if entities.get('description'):
                        updates['description'] = entities['description']
                    
                    if entities.get('location'):
                        updates['location'] = entities['location']
                    
                    # Handle time updates for Strategy 2
                    message_lower = intent_result.get('original_message', '').lower()
                    time_change_keywords = ['change time', 'move to', 'reschedule', 'new time', 'different time', 'from ', ' to ']
                    should_update_time = any(keyword in message_lower for keyword in time_change_keywords)
                    
                    if should_update_time:
                        # Use new_time if we have it (from reschedule parsing), otherwise use entities
                        target_time = new_time or entities.get('start_time')
                        target_date = entities.get('date')
                        
                        if target_time and target_date:
                            logger.info(f"Strategy 2: Updating event time to: {target_date} {target_time}")
                            
                            gst_tz = pytz.timezone('Asia/Dubai')
                            new_start = gst_tz.localize(datetime.combine(
                                datetime.strptime(target_date, '%Y-%m-%d').date(),
                                datetime.strptime(target_time, '%H:%M').time()
                            )).astimezone(pytz.UTC)
                            updates['start_time'] = new_start
                            
                            # Handle end time - prioritize explicit new_end_time over duration preservation
                            if 'new_end_time' in locals() and new_end_time:
                                # User specified both start and end times (e.g., "from 5pm to 9pm")
                                logger.info(f"Strategy 2: User specified new end time: {new_end_time}")
                                new_end = gst_tz.localize(datetime.combine(
                                    datetime.strptime(target_date, '%Y-%m-%d').date(),
                                    datetime.strptime(new_end_time, '%H:%M').time()
                                )).astimezone(pytz.UTC)
                                updates['end_time'] = new_end
                                logger.info(f"Strategy 2: Set explicit end time: {new_end}")
                            elif entities.get('end_time'):
                                # LLM parsed an end_time from the message
                                logger.info(f"Strategy 2: LLM parsed end time: {entities['end_time']}")
                                new_end = gst_tz.localize(datetime.combine(
                                    datetime.strptime(target_date, '%Y-%m-%d').date(),
                                    datetime.strptime(entities['end_time'], '%H:%M').time()
                                )).astimezone(pytz.UTC)
                                updates['end_time'] = new_end
                                logger.info(f"Strategy 2: Set LLM parsed end time: {new_end}")
                            elif event_to_update.get('end_datetime'):
                                # Preserve original duration if no new end time specified
                                try:
                                    original_start = datetime.fromisoformat(event_to_update['start_datetime'].replace('Z', '+00:00'))
                                    original_end = datetime.fromisoformat(event_to_update['end_datetime'].replace('Z', '+00:00'))
                                    duration = original_end - original_start
                                    new_end = new_start + duration
                                    updates['end_time'] = new_end
                                    logger.info(f"Strategy 2: Preserved original duration: {new_end} (duration: {duration})")
                                except Exception as e:
                                    logger.warning(f"Could not parse original event times, using 1 hour duration: {e}")
                                    updates['end_time'] = new_start + timedelta(hours=1)
                            else:
                                # Default to 1 hour if we can't get original duration
                                updates['end_time'] = new_start + timedelta(hours=1)
                                logger.info("Strategy 2: Using default 1 hour duration")
                    
                    if not updates:
                        return {
                            'success': False,
                            'message': "I didn't find any updates to make to the event. What would you like to change?"
                        }
                    
                    update_result = calendar_service.update_event(user, event_to_update['id'], **updates)
                    logger.info(f"Update result (strategy 2): {update_result}")
                    
                    if update_result['success']:
                        # Create a descriptive message about what was updated
                        update_details = []
                        if 'attendees' in updates:
                            added_attendees = [email for email in updates['attendees'] if email not in event_to_update.get('attendees', [])]
                            if added_attendees:
                                update_details.append(f"added {', '.join(added_attendees)} as attendee(s)")
                        
                        if 'title' in updates:
                            update_details.append(f"changed title to '{updates['title']}'")
                        
                        if 'location' in updates:
                            update_details.append(f"set location to '{updates['location']}'")
                        
                        if 'start_time' in updates:
                            # Convert new time back to GST for display
                            gst_tz = pytz.timezone('Asia/Dubai')
                            new_time_gst = updates['start_time'].astimezone(gst_tz)
                            time_display = new_time_gst.strftime('%I:%M %p').lstrip('0')
                            update_details.append(f"rescheduled to {time_display}")
                        
                        update_summary = " and ".join(update_details) if update_details else "made updates"
                        
                        return {
                            'success': True,
                            'message': f"✅ Successfully updated '{event_to_update['title']}' - {update_summary}."
                        }
                    else:
                        # Return specific error from calendar service
                        error_message = update_result.get('message', 'Unknown error occurred')
                        error_details = update_result.get('error', '')
                        logger.error(f"Calendar service error (strategy 2): {error_message} | Details: {error_details}")
                        return {
                            'success': False,
                            'message': f"I couldn't update the '{event_to_update['title']}' event: {error_message}"
                        }
                        
                elif len(matching_events) > 1:
                    events_text = f"I found {len(matching_events)} events matching '{search_term}':\n\n"
                    for i, event in enumerate(matching_events, 1):
                        events_text += f"{i}. *{event['title']}*\n"
                        events_text += f"   📅 {event['start']}\n\n"
                    
                    events_text += "Please be more specific about which event you'd like to update (include date/time)."
                    
                    return {
                        'success': False,
                        'message': events_text
                    }
                else:
                    return {
                        'success': False,
                        'message': f"I couldn't find any events matching '{search_term}'."
                    }
            else:
                return {
                    'success': False,
                    'message': f"I couldn't find any events matching '{search_term}'."
                }
        
        else:
            # No identifying information provided
            return {
                'success': False,
                'message': "I need more information to update the event. Please provide the event name, date, and/or what you'd like to change."
            }
            
    except Exception as e:
        logger.error(f"Error updating event: {e}")
        logger.error(f"Full traceback: {traceback.format_exc()}")
        return {
            'success': False,
            'message': f"I encountered an unexpected error while trying to update the event. Please check the event details and try again. Error: {str(e)}"
        }


async def handle_delete_event(calendar_service, user, intent_result, llm_service):
    """Handle event deletion"""
    entities = intent_result.get('entities', {})
    
    logger.info(f"Delete event handler called with entities: {entities}")
    logger.info(f"Intent result: {intent_result}")
    
    # Check if we have missing information
    if intent_result.get('missing') and intent_result.get('follow_up_question'):
        logger.info("Missing information detected, returning follow-up question")
        return {
            'success': False,
            'message': intent_result['follow_up_question']
        }
    
    try:
        # Strategy 1: If we have specific date/time, search events for that time period
        if entities.get('date') and entities.get('start_time'):
            # Parse the date and time with GST timezone
            gst_tz = pytz.timezone('Asia/Dubai')  # GST = GMT+4
            event_date = datetime.strptime(entities['date'], '%Y-%m-%d')
            start_time = datetime.strptime(entities['start_time'], '%H:%M').time()
            
            # Create timezone-aware datetime for the specific time in GST
            event_datetime = gst_tz.localize(datetime.combine(event_date.date(), start_time))
            
            # Convert to UTC for API calls (Google Calendar API expects UTC)
            event_datetime_utc = event_datetime.astimezone(pytz.UTC)
            time_min = event_datetime_utc - timedelta(minutes=30)  # 30 min window
            time_max = event_datetime_utc + timedelta(minutes=180)  # 3 hour window
            
            logger.info(f"Searching for events between {time_min} and {time_max} UTC (user time: {event_datetime})")
            
            # List events in that time window
            result = calendar_service.list_events(
                user=user,
                time_min=time_min,
                time_max=time_max,
                max_results=20
            )
            
            if result['success'] and result['events']:
                logger.info(f"Found {len(result['events'])} events in time window. Events: {[e['title'] for e in result['events']]}")
                
                matching_events = []
                query_title = entities.get('title', '').lower() if entities.get('title') else ''
                event_query = entities.get('event_query', '').lower() if entities.get('event_query') else ''
                
                logger.info(f"Searching for events with title: '{query_title}' or query: '{event_query}'")
                
                for event in result['events']:
                    event_title = event.get('title', '').lower()
                    logger.info(f"Checking event: '{event['title']}' against query")
                    
                    # Match by title if provided
                    if query_title and query_title in event_title:
                        matching_events.append(event)
                        logger.info(f"Matched by title: '{event['title']}'")
                    elif event_query and event_query in event_title:
                        matching_events.append(event)
                        logger.info(f"Matched by event_query: '{event['title']}'")
                    elif event_query and event_query in event_title:
                        matching_events.append(event)
                        logger.info(f"Matched by event_query: '{event['title']}'")
                    elif not query_title and not event_query:
                        # If no title specified, add all events in time window
                        matching_events.append(event)
                        logger.info(f"Added event (no specific query): '{event['title']}'")
                
                logger.info(f"Found {len(matching_events)} matching events")
                
                if len(matching_events) == 1:
                    # Perfect match - delete the event
                    event_to_delete = matching_events[0]
                    logger.info(f"Attempting to delete event: '{event_to_delete['title']}' with ID: {event_to_delete['id']}")
                    
                    delete_result = calendar_service.delete_event(user, event_to_delete['id'])
                    logger.info(f"Delete result: {delete_result}")
                    
                    if delete_result['success']:
                        return {
                            'success': True,
                            'message': f"✅ Successfully deleted '{event_to_delete['title']}' on {entities['date']} at {entities['start_time']}."
                        }
                    else:
                        return delete_result
                        
                elif len(matching_events) > 1:
                    # Multiple matches - ask for clarification
                    events_text = "I found multiple events matching your criteria:\n\n"
                    for i, event in enumerate(matching_events, 1):
                        events_text += f"{i}. *{event['title']}*\n"
                        events_text += f"   📅 {event['start']}\n\n"
                    
                    events_text += "Please be more specific about which event you'd like to delete."
                    
                    return {
                        'success': False,
                        'message': events_text
                    }
                else:
                    return {
                        'success': False,
                        'message': f"I couldn't find any events matching '{entities.get('title', 'your criteria')}' on {entities['date']} around {entities['start_time']}."
                    }
        
        # Strategy 2: Search by event name/query only
        elif entities.get('event_query') or entities.get('title'):
            search_term = entities.get('event_query') or entities.get('title')
            
            # If we have a date, limit search to that day
            if entities.get('date'):
                gst_tz = pytz.timezone('Asia/Dubai')  # GST = GMT+4
                event_date = datetime.strptime(entities['date'], '%Y-%m-%d')
                time_min = gst_tz.localize(event_date.replace(hour=0, minute=0, second=0))
                time_max = gst_tz.localize(event_date.replace(hour=23, minute=59, second=59))
                
                # Convert to UTC for API calls
                time_min_utc = time_min.astimezone(pytz.UTC)
                time_max_utc = time_max.astimezone(pytz.UTC)
                
                logger.info(f"Searching for '{search_term}' on {entities['date']} (UTC: {time_min_utc} to {time_max_utc})")
                
                result = calendar_service.list_events(
                    user=user,
                    time_min=time_min_utc,
                    time_max=time_max_utc,
                    max_results=50
                )
            else:
                # Search all upcoming events
                logger.info(f"Searching for '{search_term}' in all upcoming events")
                result = calendar_service.search_events(user, search_term)
            
            if result['success'] and result['events']:
                matching_events = []
                search_lower = search_term.lower()
                
                for event in result['events']:
                    event_title = event.get('title', '').lower()
                    if search_lower in event_title:
                        matching_events.append(event)
                
                if len(matching_events) == 1:
                    # Perfect match - delete the event
                    event_to_delete = matching_events[0]
                    logger.info(f"Attempting to delete event (strategy 2): '{event_to_delete['title']}' with ID: {event_to_delete['id']}")
                    
                    delete_result = calendar_service.delete_event(user, event_to_delete['id'])
                    logger.info(f"Delete result (strategy 2): {delete_result}")
                    
                    if delete_result['success']:
                        return {
                            'success': True,
                            'message': f"✅ Successfully deleted '{event_to_delete['title']}'."
                        }
                    else:
                        return delete_result
                        
                elif len(matching_events) > 1:
                    # Multiple matches - ask for clarification
                    events_text = f"I found {len(matching_events)} events matching '{search_term}':\n\n"
                    for i, event in enumerate(matching_events, 1):
                        events_text += f"{i}. *{event['title']}*\n"
                        events_text += f"   📅 {event['start']}\n\n"
                    
                    events_text += "Please be more specific about which event you'd like to delete (include date/time)."
                    
                    return {
                        'success': False,
                        'message': events_text
                    }
                else:
                    return {
                        'success': False,
                        'message': f"I couldn't find any events matching '{search_term}'."
                    }
            else:
                return {
                    'success': False,
                    'message': f"I couldn't find any events matching '{search_term}'."
                }
        
        else:
            # No identifying information provided
            return {
                'success': False,
                'message': "I need more information to delete the event. Please provide the event name, date, and/or time."
            }
            
    except Exception as e:
        logger.error(f"Error deleting event: {e}")
        return {
            'success': False,
            'message': f"I encountered an error while trying to delete the event: {str(e)}"
        }


async def handle_list_events(calendar_service, user, intent_result):
    """Handle listing events"""
    entities = intent_result.get('entities', {})
    
    try:
        # Determine time range based on user input
        gst_tz = pytz.timezone('Asia/Dubai')  # GST = GMT+4
        
        # Get current time in GST
        now_gst = datetime.now(gst_tz)
        time_min = now_gst
        time_max = now_gst + timedelta(days=7)  # Default: next 7 days
        
        # If user specified a specific date, show events for that day
        if entities.get('date'):
            try:
                specific_date = datetime.strptime(entities['date'], '%Y-%m-%d')
                # Create timezone-aware datetime for the specific date in GST
                time_min = gst_tz.localize(specific_date.replace(hour=0, minute=0, second=0))
                time_max = gst_tz.localize(specific_date.replace(hour=23, minute=59, second=59))
            except ValueError:
                logger.warning(f"Could not parse date: {entities['date']}")
        
        # Convert to UTC for API calls
        time_min_utc = time_min.astimezone(pytz.UTC)
        time_max_utc = time_max.astimezone(pytz.UTC)
        
        logger.info(f"Listing events between {time_min_utc} and {time_max_utc} UTC (user time: {time_min} to {time_max})")
        
        result = calendar_service.list_events(
            user=user,
            time_min=time_min_utc,
            time_max=time_max_utc,
            max_results=20
        )
        
        if result['success'] and result['events']:
            # Format the time range for display
            if entities.get('date'):
                date_str = time_min.strftime('%A, %B %d, %Y')
                events_text = f"📅 Your events on {date_str}:\n\n"
            else:
                events_text = "📅 Your upcoming events:\n\n"
                
            for event in result['events']:
                events_text += f"• *{event['title']}*\n"
                events_text += f"  📅 {event['start']}\n"
                if event.get('location'):
                    events_text += f"  📍 {event['location']}\n"
                events_text += "\n"
            
            return {
                'success': True,
                'message': events_text
            }
        else:
            if entities.get('date'):
                date_str = time_min.strftime('%A, %B %d, %Y')
                message = f"📅 You have no events scheduled on {date_str}."
            else:
                message = "📅 You have no upcoming events in the next week."
                
            return {
                'success': True,
                'message': message
            }
    except Exception as e:
        logger.error(f"Error listing events: {e}")
        return {
            'success': False,
            'message': "I couldn't retrieve your events. Please try again."
        }


async def handle_search_events(calendar_service, user, intent_result):
    """Handle event search"""
    entities = intent_result.get('entities', {})
    query = entities.get('event_query')
    
    if not query:
        return {
            'success': False,
            'message': "Please specify what you want to search for."
        }
    
    try:
        result = calendar_service.search_events(user, query)
        
        if result['success'] and result['events']:
            events_text = f"🔍 Found {len(result['events'])} events matching '{query}':\n\n"
            for event in result['events']:
                events_text += f"• *{event['title']}*\n"
                events_text += f"  📅 {event['start']}\n"
                if event.get('location'):
                    events_text += f"  📍 {event['location']}\n"
                events_text += "\n"
            
            return {
                'success': True,
                'message': events_text
            }
        else:
            return {
                'success': True,
                'message': f"🔍 No events found matching '{query}'."
            }
    except Exception as e:
        logger.error(f"Error searching events: {e}")
        return {
            'success': False,
            'message': "I couldn't search your events. Please try again."
        }


async def handle_get_availability(calendar_service, user, intent_result):
    """Handle checking availability/free time"""
    entities = intent_result.get('entities', {})
    
    try:
        # Determine time range based on user input
        gst_tz = pytz.timezone('Asia/Dubai')  # GST = GMT+4
        
        # Get date and time from entities
        date_str = entities.get('date')
        start_time_str = entities.get('start_time')
        end_time_str = entities.get('end_time')
        
        if not date_str:
            # If no date specified, use today
            date_str = datetime.now(gst_tz).strftime('%Y-%m-%d')
        
        if not start_time_str:
            return {
                'success': False,
                'message': "Please specify the time you want to check availability for."
            }
        
        # Parse the date and time
        try:
            specific_date = datetime.strptime(date_str, '%Y-%m-%d')
            
            # Parse start time
            start_hour, start_minute = map(int, start_time_str.split(':'))
            time_min = gst_tz.localize(specific_date.replace(hour=start_hour, minute=start_minute, second=0))
            
            # Parse end time or default to 1 hour later
            if end_time_str:
                end_hour, end_minute = map(int, end_time_str.split(':'))
                time_max = gst_tz.localize(specific_date.replace(hour=end_hour, minute=end_minute, second=0))
            else:
                # Default to checking just the specific time (1 minute window)
                time_max = time_min + timedelta(minutes=1)
            
        except ValueError as e:
            logger.warning(f"Could not parse date/time: {date_str}, {start_time_str}, {end_time_str} - {e}")
            return {
                'success': False,
                'message': "I couldn't understand the date or time format. Please try again."
            }
        
        # Convert to UTC for API calls
        time_min_utc = time_min.astimezone(pytz.UTC)
        time_max_utc = time_max.astimezone(pytz.UTC)
        
        logger.info(f"Checking availability between {time_min_utc} and {time_max_utc} UTC (user time: {time_min} to {time_max})")
        
        # Get events in the specified time range
        result = calendar_service.list_events(
            user=user,
            time_min=time_min_utc,
            time_max=time_max_utc,
            max_results=50
        )
        
        if result['success']:
            events = result['events']
            
            # Format the response
            date_display = time_min.strftime('%A, %B %d, %Y')
            
            if end_time_str:
                time_display = f"from {time_min.strftime('%I:%M %p')} to {time_max.strftime('%I:%M %p')}"
            else:
                time_display = f"at {time_min.strftime('%I:%M %p')}"
            
            if events:
                # Found events - not available
                response_text = format_availability_response(events, date_display, time_display)
                
                return {
                    'success': True,
                    'message': response_text
                }
            else:
                # No events found - available
                response_text = f"✅ You're free {time_display} on {date_display}! No events scheduled."
                
                return {
                    'success': True,
                    'message': response_text
                }
        else:
            return {
                'success': False,
                'message': "I couldn't check your calendar availability. Please try again."
            }
            
    except Exception as e:
        logger.error(f"Error checking availability: {e}")
        return {
            'success': False,
            'message': "I couldn't check your availability. Please try again."
        }


async def handle_add_meet_link(calendar_service, user, intent_result, llm_service):
    """Handle adding Google Meet link to an existing event"""
    entities = intent_result.get('entities', {})
    
    try:
        # Extract search parameters
        event_query = entities.get('event_query', entities.get('title', ''))
        date_str = entities.get('date')
        start_time = entities.get('start_time')
        
        if not event_query:
            return {
                'success': False,
                'message': "I need to know which event you want to add a Google Meet link to. Please specify the event name."
            }
        
        # Search for the event
        search_params = {'query': event_query}
        
        # If date is provided, search within that day
        if date_str:
            try:
                import pytz
                gst_tz = pytz.timezone('Asia/Dubai')
                search_date = datetime.strptime(date_str, '%Y-%m-%d')
                time_min = gst_tz.localize(search_date.replace(hour=0, minute=0, second=0))
                time_max = gst_tz.localize(search_date.replace(hour=23, minute=59, second=59))
                
                # Use list_events for date-specific search
                search_result = calendar_service.list_events(
                    user=user,
                    time_min=time_min.astimezone(pytz.UTC),
                    time_max=time_max.astimezone(pytz.UTC),
                    max_results=50
                )
                
                # Filter events by query
                if search_result['success']:
                    events = search_result['events']
                    filtered_events = []
                    
                    for event in events:
                        title = event.get('title', '').lower()
                        query_lower = event_query.lower()
                        
                        # Check for exact match or partial match
                        if query_lower in title or title in query_lower:
                            filtered_events.append(event)
                    
                    events = filtered_events
                else:
                    return search_result
                    
            except Exception as e:
                logger.warning(f"Date parsing failed, falling back to general search: {e}")
                # Fall back to general search
                search_result = calendar_service.search_events(user=user, query=event_query)
                if not search_result['success']:
                    return search_result
                events = search_result['events']
        else:
            # General search
            search_result = calendar_service.search_events(user=user, query=event_query)
            if not search_result['success']:
                return search_result
            events = search_result['events']
        
        if not events:
            return {
                'success': False,
                'message': f"I couldn't find any events matching '{event_query}'. Please check the event name and try again."
            }
        
        # If multiple events found, pick the best match
        target_event = None
        
        if len(events) == 1:
            target_event = events[0]
        else:
            # Try to find the best match
            for event in events:
                title = event.get('title', '').lower()
                query_lower = event_query.lower()
                
                # Prefer exact matches
                if title == query_lower:
                    target_event = event
                    break
                    
                # If start time is specified, use it for matching
                if start_time:
                    event_start = event.get('start', '')
                    if start_time in event_start:
                        target_event = event
                        break
            
            # If no exact match and no time filter, use the first event
            if not target_event:
                target_event = events[0]
        
        # Add Google Meet link to the selected event
        result = calendar_service.generate_meet_link_for_event(
            user=user,
            event_id=target_event['id']
        )
        
        if result['success']:
            event_title = target_event.get('title', 'the event')
            meet_link = result.get('meet_link', '')
            
            if meet_link:
                return {
                    'success': True,
                    'message': f"✅ Google Meet link added to *{event_title}*!\n\n🔗 [Join Meeting]({meet_link})"
                }
            else:
                return {
                    'success': True,
                    'message': f"✅ Google Meet link added to *{event_title}*! You can find the meeting link in your calendar event."
                }
        else:
            return result
            
    except Exception as e:
        logger.error(f"Error adding Google Meet link: {e}")
        return {
            'success': False,
            'message': "I encountered an error while adding the Google Meet link. Please try again."
        }


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors with detailed logging and user feedback"""
    error = context.error
    logger.error(f"Exception while handling update {update}: {error}")
    
    # Import here to avoid circular imports
    from telegram.error import NetworkError, TimedOut, RetryAfter, BadRequest
    
    # Don't send messages for network errors (they'll be retried automatically)
    if isinstance(error, (NetworkError, TimedOut)):
        logger.warning(f"Network error: {error}. This will be retried automatically.")
        return
    
    # Don't send messages for rate limiting (handled automatically)
    if isinstance(error, RetryAfter):
        logger.warning(f"Rate limited: {error}. Will retry after {error.retry_after} seconds.")
        return
    
    # Only send user messages for other types of errors
    if isinstance(update, Update) and update.message:
        try:
            if isinstance(error, BadRequest):
                await update.message.reply_text(
                    "❌ There was an issue with your request. Please check your message and try again."
                )
            else:
                await update.message.reply_text(
                    "❌ Sorry, something went wrong. Please try again or contact support if the problem persists."
                )
        except Exception as send_error:
            logger.error(f"Failed to send error message to user: {send_error}")


async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button callback queries from inline keyboards"""
    query = update.callback_query
    user = update.effective_user
    chat_id = update.effective_chat.id
    
    logger.info(f"Button callback received: {query.data} from user {user.first_name}")
    
    # Answer the callback query to remove the loading state
    await query.answer()
    
    # Get database session
    db_gen = get_db()
    db = next(db_gen)
    
    try:
        logger.info(f"Processing callback data: {query.data}")
        
        # Get or create user
        user_service = UserService(db)
        db_user = user_service.get_or_create_user(
            telegram_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name
        )
        logger.info(f"Got user: {db_user.id}")
        
        # Get or create session
        session_service = SessionService(db)
        session = session_service.get_or_create_session(db_user, chat_id)
        logger.info(f"Got session: {session.id}")
        
        # Initialize services
        calendar_service = CalendarService(db)
        
        # Handle different callback data
        if query.data.startswith("conflict_"):
            action = query.data.replace("conflict_", "")
            logger.info(f"Handling conflict action: {action}")
            recent_messages = session_service.get_context_messages(session, limit=5)
            
            conflict_result = await handle_conflict_resolution(
                action, recent_messages, calendar_service, db_user, session_service, session
            )
            
            logger.info(f"Conflict resolution result: {conflict_result}")
            
            if conflict_result:
                # Edit the original message to remove the buttons and add the response
                response_text = query.message.text + f"\n\n✅ **Your choice:** {action.title()}\n\n{conflict_result['message']}"
                logger.info(f"About to edit message with text: {response_text[:200]}...")
                
                try:
                    await query.edit_message_text(
                        text=response_text,
                        parse_mode='Markdown'
                    )
                    logger.info("Message edited successfully")
                except Exception as edit_error:
                    logger.error(f"Error editing message: {edit_error}")
                    # Fallback: send a new message instead
                    await query.message.reply_text(conflict_result['message'])
                    logger.info("Sent fallback message")
                
                # Add the bot response to session
                session_service.add_message(session, "bot", conflict_result['message'])
                logger.info("Added bot response to session")
            else:
                logger.warning("No conflict_result returned, not sending response")
                await query.edit_message_text("❌ Unable to process your request. Please try again.")
        else:
            # Fallback for unknown callback data
            logger.warning(f"Unknown callback data: {query.data}")
            await query.edit_message_text("❌ Unknown action. Please try again.")
        
    except Exception as e:
        logger.error(f"Error handling button callback: {e}")
        logger.error(f"Full traceback: {traceback.format_exc()}")
        try:
            await query.edit_message_text("❌ Sorry, I encountered an error processing your choice. Please try again.")
        except Exception as fallback_error:
            logger.error(f"Error sending fallback message: {fallback_error}")
    finally:
        db.close()


def setup_handlers(application):
    """Set up all bot handlers"""
    from telegram.ext import CommandHandler, MessageHandler, CallbackQueryHandler, filters
    
    # Command handlers
    application.add_handler(CommandHandler("start", start_handler))
    application.add_handler(CommandHandler("help", help_handler))
    application.add_handler(CommandHandler("auth", auth_handler))
    
    # Callback query handler for inline keyboard buttons
    application.add_handler(CallbackQueryHandler(button_callback_handler))
    
    # Message handler for all text messages
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    
    # Error handler
    application.add_error_handler(error_handler)
