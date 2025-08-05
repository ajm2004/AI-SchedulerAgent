"""
Google Calendar integration service
"""

from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import json
import logging

from app.models import User, CalendarEvent
from app.services.auth_service import AuthService

logger = logging.getLogger(__name__)


class CalendarService:
    """Service for Google Calendar operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.auth_service = AuthService(db)
    
    def get_calendar_service(self, user: User):
        """Get authenticated Google Calendar service"""
        credentials = self.auth_service.get_user_credentials(user)
        if not credentials:
            raise ValueError("User not authenticated with Google")
        
        return build('calendar', 'v3', credentials=credentials)
    
    def create_event(
        self,
        user: User,
        title: str,
        start_time: datetime,
        end_time: datetime,
        description: Optional[str] = None,
        location: Optional[str] = None,
        attendees: Optional[List[str]] = None,
        timezone_str: str = "UTC",
        check_conflicts: bool = True,
        add_google_meet: bool = False
    ) -> Dict[str, Any]:
        """Create a calendar event"""
        try:
            # Check for conflicts if requested
            if check_conflicts:
                conflicts = self.check_conflicts(user, start_time, end_time)
                if conflicts['has_conflicts']:
                    return {
                        'success': False,
                        'conflicts': conflicts['events'],
                        'message': 'Time conflict detected',
                        'type': 'conflict',
                        'proposed_event': {
                            'title': title,
                            'start_time': start_time.isoformat(),
                            'end_time': end_time.isoformat(),
                            'description': description,
                            'location': location,
                            'attendees': attendees or []
                        }
                    }
            
            service = self.get_calendar_service(user)
            
            # Prepare event data
            event_data = {
                'summary': title,
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': timezone_str,
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': timezone_str,
                },
            }
            
            if description:
                event_data['description'] = description
            
            if location:
                event_data['location'] = location
            
            if attendees:
                event_data['attendees'] = [{'email': email} for email in attendees]
            
            # Add Google Meet link if requested
            if add_google_meet:
                event_data['conferenceData'] = {
                    'createRequest': {
                        'requestId': f"meet_{user.id}_{int(start_time.timestamp())}",
                        'conferenceSolutionKey': {
                            'type': 'hangoutsMeet'
                        }
                    }
                }
            
            # Create event
            event = service.events().insert(
                calendarId='primary', 
                body=event_data,
                conferenceDataVersion=1 if add_google_meet else 0
            ).execute()
            
            # Store in database
            calendar_event = CalendarEvent(
                user_id=user.id,
                google_event_id=event['id'],
                calendar_id='primary',
                title=title,
                description=description,
                start_time=start_time,
                end_time=end_time,
                timezone=timezone_str,
                location=location,
                attendees=json.dumps(attendees) if attendees else None
            )
            
            self.db.add(calendar_event)
            self.db.commit()
            
            # Extract Google Meet link if available
            meet_link = None
            if add_google_meet:
                conference_data = event.get('conferenceData', {})
                entry_points = conference_data.get('entryPoints', [])
                
                for entry_point in entry_points:
                    if entry_point.get('entryPointType') == 'video':
                        meet_link = entry_point.get('uri')
                        break
            
            logger.info(f"Created event '{title}' for user {user.id}")
            result_data = {
                'success': True,
                'event_id': event['id'],
                'event_url': event.get('htmlLink'),
                'message': f"Event '{title}' created successfully"
            }
            
            if meet_link:
                result_data['meet_link'] = meet_link
                result_data['message'] += " with Google Meet link"
            
            return result_data
            
        except Exception as e:
            logger.error(f"Error creating event for user {user.id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': f"Failed to create event: {str(e)}"
            }
    
    def update_event(
        self,
        user: User,
        event_id: str,
        **updates
    ) -> Dict[str, Any]:
        """Update an existing calendar event"""
        try:
            service = self.get_calendar_service(user)
            
            # Get current event
            event = service.events().get(calendarId='primary', eventId=event_id).execute()
            
            # Update fields
            if 'title' in updates:
                event['summary'] = updates['title']
            
            if 'description' in updates:
                event['description'] = updates['description']
            
            if 'location' in updates:
                event['location'] = updates['location']
            
            if 'start_time' in updates:
                event['start']['dateTime'] = updates['start_time'].isoformat()
            
            if 'end_time' in updates:
                event['end']['dateTime'] = updates['end_time'].isoformat()
            
            if 'attendees' in updates:
                event['attendees'] = [{'email': email} for email in updates['attendees']]
            
            # Update event
            updated_event = service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event
            ).execute()
            
            # Update database record
            calendar_event = self.db.query(CalendarEvent).filter(
                CalendarEvent.user_id == user.id,
                CalendarEvent.google_event_id == event_id
            ).first()
            
            if calendar_event:
                for key, value in updates.items():
                    if hasattr(calendar_event, key):
                        if key == 'attendees' and value:
                            setattr(calendar_event, key, json.dumps(value))
                        else:
                            setattr(calendar_event, key, value)
                self.db.commit()
            
            logger.info(f"Updated event {event_id} for user {user.id}")
            return {
                'success': True,
                'event_id': event_id,
                'message': "Event updated successfully"
            }
            
        except Exception as e:
            logger.error(f"Error updating event {event_id} for user {user.id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': f"Failed to update event: {str(e)}"
            }
    
    def delete_event(self, user: User, event_id: str) -> Dict[str, Any]:
        """Delete a calendar event"""
        try:
            service = self.get_calendar_service(user)
            
            # Delete from Google Calendar
            service.events().delete(calendarId='primary', eventId=event_id).execute()
            
            # Delete from database
            calendar_event = self.db.query(CalendarEvent).filter(
                CalendarEvent.user_id == user.id,
                CalendarEvent.google_event_id == event_id
            ).first()
            
            if calendar_event:
                self.db.delete(calendar_event)
                self.db.commit()
            
            logger.info(f"Deleted event {event_id} for user {user.id}")
            return {
                'success': True,
                'message': "Event deleted successfully"
            }
            
        except Exception as e:
            logger.error(f"Error deleting event {event_id} for user {user.id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': f"Failed to delete event: {str(e)}"
            }
    
    def list_events(
        self,
        user: User,
        time_min: Optional[datetime] = None,
        time_max: Optional[datetime] = None,
        max_results: int = 10
    ) -> Dict[str, Any]:
        """List calendar events"""
        try:
            service = self.get_calendar_service(user)
            
            # Prepare parameters
            params = {
                'calendarId': 'primary',
                'maxResults': max_results,
                'singleEvents': True,
                'orderBy': 'startTime'
            }
            
            if time_min:
                params['timeMin'] = time_min.isoformat()
            
            if time_max:
                params['timeMax'] = time_max.isoformat()
            
            # Get events
            events_result = service.events().list(**params).execute()
            events = events_result.get('items', [])
            
            # Format events
            formatted_events = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                end = event['end'].get('dateTime', event['end'].get('date'))
                
                formatted_events.append({
                    'id': event['id'],
                    'title': event.get('summary', 'No Title'),
                    'start': start,
                    'end': end,
                    'description': event.get('description'),
                    'location': event.get('location'),
                    'attendees': [
                        attendee.get('email') 
                        for attendee in event.get('attendees', [])
                    ],
                    'html_link': event.get('htmlLink')
                })
            
            logger.info(f"Retrieved {len(formatted_events)} events for user {user.id}")
            return {
                'success': True,
                'events': formatted_events,
                'count': len(formatted_events)
            }
            
        except Exception as e:
            logger.error(f"Error listing events for user {user.id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': f"Failed to retrieve events: {str(e)}"
            }
    
    def search_events(self, user: User, query: str) -> Dict[str, Any]:
        """Search for events by query"""
        try:
            service = self.get_calendar_service(user)
            
            events_result = service.events().list(
                calendarId='primary',
                q=query,
                maxResults=25,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            # Format events
            formatted_events = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                end = event['end'].get('dateTime', event['end'].get('date'))
                
                formatted_events.append({
                    'id': event['id'],
                    'title': event.get('summary', 'No Title'),
                    'start': start,
                    'end': end,
                    'description': event.get('description'),
                    'location': event.get('location'),
                    'attendees': [
                        attendee.get('email') 
                        for attendee in event.get('attendees', [])
                    ]
                })
            
            logger.info(f"Found {len(formatted_events)} events for query '{query}' for user {user.id}")
            return {
                'success': True,
                'events': formatted_events,
                'count': len(formatted_events)
            }
            
        except Exception as e:
            logger.error(f"Error searching events for user {user.id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': f"Failed to search events: {str(e)}"
            }

    def check_conflicts(self, user: User, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """Check for conflicting events in the given time range"""
        try:
            service = self.get_calendar_service(user)
            
            # Get events in the time range
            events_result = service.events().list(
                calendarId='primary',
                timeMin=start_time.isoformat(),
                timeMax=end_time.isoformat(),
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            conflicting_events = []
            for event in events:
                event_start = event['start'].get('dateTime', event['start'].get('date'))
                event_end = event['end'].get('dateTime', event['end'].get('date'))
                
                # Parse event times
                if 'T' in event_start:  # datetime format
                    event_start_dt = datetime.fromisoformat(event_start.replace('Z', '+00:00'))
                    event_end_dt = datetime.fromisoformat(event_end.replace('Z', '+00:00'))
                    
                    # Check for overlap
                    if (start_time < event_end_dt and end_time > event_start_dt):
                        conflicting_events.append({
                            'id': event['id'],
                            'title': event.get('summary', 'No Title'),
                            'start': event_start,
                            'end': event_end,
                            'location': event.get('location'),
                            'attendees': [
                                attendee.get('email') 
                                for attendee in event.get('attendees', [])
                            ]
                        })
            
            return {
                'has_conflicts': len(conflicting_events) > 0,
                'events': conflicting_events,
                'count': len(conflicting_events)
            }
            
        except Exception as e:
            logger.error(f"Error checking conflicts for user {user.id}: {e}")
            return {
                'has_conflicts': False,
                'events': [],
                'count': 0,
                'error': str(e)
            }

    def create_event_force(
        self,
        user: User,
        title: str,
        start_time: datetime,
        end_time: datetime,
        description: Optional[str] = None,
        location: Optional[str] = None,
        attendees: Optional[List[str]] = None,
        timezone_str: str = "UTC",
        add_google_meet: bool = False
    ) -> Dict[str, Any]:
        """Create event without conflict checking (force creation)"""
        return self.create_event(
            user, title, start_time, end_time, description, 
            location, attendees, timezone_str, check_conflicts=False, add_google_meet=add_google_meet
        )
    
    def generate_meet_link_for_event(
        self,
        user: User,
        event_id: str
    ) -> Dict[str, Any]:
        """Add a Google Meet link to an existing event"""
        try:
            service = self.get_calendar_service(user)
            
            # Get the current event
            event = service.events().get(calendarId='primary', eventId=event_id).execute()
            
            # Add conference data for Google Meet
            event['conferenceData'] = {
                'createRequest': {
                    'requestId': f"meet_{user.id}_{int(datetime.now().timestamp())}",
                    'conferenceSolutionKey': {
                        'type': 'hangoutsMeet'
                    }
                }
            }
            
            # Update the event with conference data
            updated_event = service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event,
                conferenceDataVersion=1
            ).execute()
            
            # Extract the Meet link from the updated event
            meet_link = None
            conference_data = updated_event.get('conferenceData', {})
            entry_points = conference_data.get('entryPoints', [])
            
            for entry_point in entry_points:
                if entry_point.get('entryPointType') == 'video':
                    meet_link = entry_point.get('uri')
                    break
            
            logger.info(f"Added Google Meet link to event {event_id} for user {user.id}")
            return {
                'success': True,
                'event_id': event_id,
                'meet_link': meet_link,
                'message': f"Google Meet link added to event successfully"
            }
            
        except Exception as e:
            logger.error(f"Error adding Google Meet link to event {event_id} for user {user.id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': f"Failed to add Google Meet link: {str(e)}"
            }
