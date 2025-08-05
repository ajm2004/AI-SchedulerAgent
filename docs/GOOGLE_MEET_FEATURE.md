# Google Meet Link Generation Feature

## Overview

The AI Scheduler Agent now supports automatic Google Meet link generation for calendar events based on user requests. This feature allows users to create video meetings and add Google Meet links to existing events using natural language.

## Features Added

### 1. Automatic Google Meet Detection
The LLM service now detects when users request video meetings using keywords like:
- "video call"
- "Google Meet"
- "online meeting" 
- "virtual meeting"
- "video meeting"

### 2. New Event Creation with Google Meet
When creating new events, users can request Google Meet links:
```
User: "Schedule a video call with John tomorrow at 3pm"
Bot: "Great! I've created your video call with John on Tuesday at 3 PM with Google Meet."
     🔗 [Join Meeting](https://meet.google.com/abc-defg-hij)
     🔗 [View Event](https://calendar.google.com/calendar/event?eid=xyz)
```

### 3. Adding Google Meet to Existing Events
Users can add Google Meet links to existing calendar events:
```
User: "Add a Google Meet link to my CEO meeting tomorrow"
Bot: "✅ Google Meet link added to your CEO meeting!"
     🔗 [Join Meeting](https://meet.google.com/abc-defg-hij)
```

## Technical Implementation

### 1. LLM Service Updates (`app/services/llm_service.py`)
- Added `add_google_meet` entity extraction
- New intent `add_meet_link` for adding Meet links to existing events
- Enhanced prompt with Google Meet detection examples
- Improved response formatting for Meet links

### 2. Calendar Service Updates (`app/services/calendar_service.py`)
- Enhanced `create_event()` method with `add_google_meet` parameter
- Enhanced `create_event_force()` method with `add_google_meet` parameter
- New `generate_meet_link_for_event()` method for existing events
- Automatic Meet link extraction from Google Calendar API responses

### 3. Handler Updates (`app/telegram/handlers.py`)
- Updated event creation handlers to pass `add_google_meet` parameter
- New `handle_add_meet_link()` handler for existing events
- Enhanced conflict resolution to maintain Google Meet settings

## Usage Examples

### Creating New Events with Video
```
✅ "Schedule a video call with John tomorrow at 3pm"
✅ "Create a Google Meet meeting for the team standup at 10am Monday"
✅ "Book an online meeting with the client at 2pm Friday"
✅ "Schedule a virtual meeting with Sarah next Tuesday at 9am"
```

### Adding Meet Links to Existing Events
```
✅ "Add a Google Meet link to my CEO meeting tomorrow"
✅ "Add video call to the sales meeting on Friday at 3pm"
✅ "Generate a Google Meet link for the project review at 2pm"
```

### Regular Meetings (No Video)
```
✅ "Create a meeting with John tomorrow at 3pm" → No Google Meet (correct)
✅ "Schedule lunch with Sarah at 12pm" → No Google Meet (correct)
```

## Google Calendar API Integration

The feature uses Google Calendar's `conferenceData` field:

```python
event_data['conferenceData'] = {
    'createRequest': {
        'requestId': f"meet_{user.id}_{timestamp}",
        'conferenceSolutionKey': {
            'type': 'hangoutsMeet'
        }
    }
}
```

## Configuration Requirements

- Requires `conferenceDataVersion=1` when creating/updating events with Google Meet
- Google Calendar API automatically generates unique Meet links
- Meet links are extracted from the API response `conferenceData.entryPoints`

## Error Handling

- Graceful fallback if Google Meet generation fails
- Clear error messages for users
- Maintains event creation even if Meet link fails

## Testing

Run the test suite to verify functionality:
```bash
python test_google_meet.py
```

The test verifies:
- ✅ LLM intent detection for Google Meet requests
- ✅ Calendar service integration
- ✅ Response formatting with proper links
- ✅ Handler integration

## Future Enhancements

Potential improvements for this feature:
- Support for other video platforms (Zoom, Teams)
- Custom Meet link settings
- Meeting recording options
- Automatic meeting reminders with Meet links
- Bulk addition of Meet links to multiple events
