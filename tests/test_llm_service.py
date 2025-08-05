"""
Test LLM service functionality
"""

import pytest
from unittest.mock import Mock, patch
from app.services import LLMService


@pytest.fixture
def llm_service():
    """Create LLM service instance for testing"""
    with patch('app.services.llm_service.genai') as mock_genai:
        mock_model = Mock()
        mock_genai.GenerativeModel.return_value = mock_model
        service = LLMService()
        service.model = mock_model
        return service


def test_parse_calendar_intent_create_event(llm_service):
    """Test parsing create event intent"""
    # Mock LLM response
    mock_response = Mock()
    mock_response.text = '''
    {
        "intent": "create_event",
        "entities": {
            "title": "Meeting with John",
            "date": "2024-01-15",
            "start_time": "14:00",
            "end_time": "15:00",
            "description": null,
            "location": null,
            "attendees": ["john@example.com"],
            "timezone": null,
            "recurrence": null,
            "event_query": null
        },
        "confidence": 90,
        "missing": [],
        "follow_up_question": null
    }
    '''
    
    llm_service.model.generate_content.return_value = mock_response
    
    result = llm_service.parse_calendar_intent("Schedule a meeting with John tomorrow at 2 PM")
    
    assert result['intent'] == 'create_event'
    assert result['entities']['title'] == 'Meeting with John'
    assert result['entities']['date'] == '2024-01-15'
    assert result['entities']['start_time'] == '14:00'
    assert result['confidence'] == 90


def test_parse_calendar_intent_fallback(llm_service):
    """Test fallback parsing when LLM fails"""
    # Mock LLM to raise exception
    llm_service.model.generate_content.side_effect = Exception("API Error")
    
    result = llm_service.parse_calendar_intent("schedule meeting")
    
    assert result['intent'] == 'create_event'
    assert result['confidence'] == 30
    assert 'missing' in result


def test_generate_response_success(llm_service):
    """Test response generation for successful operation"""
    mock_response = Mock()
    mock_response.text = "Great! I've created your meeting with John on Tuesday at 3 PM."
    
    llm_service.model.generate_content.return_value = mock_response
    
    intent_result = {'intent': 'create_event', 'entities': {'title': 'Meeting'}}
    calendar_result = {'success': True, 'message': 'Event created'}
    
    response = llm_service.generate_response(intent_result, calendar_result)
    
    assert "created" in response.lower()


def test_generate_response_fallback(llm_service):
    """Test fallback response generation"""
    # Mock LLM to raise exception
    llm_service.model.generate_content.side_effect = Exception("API Error")
    
    intent_result = {'intent': 'create_event'}
    calendar_result = {'success': True, 'message': 'Event created successfully'}
    
    response = llm_service.generate_response(intent_result, calendar_result)
    
    assert response == 'Event created successfully'


def test_post_process_entities(llm_service):
    """Test entity post-processing"""
    result = {
        'entities': {
            'attendees': 'john@example.com, jane@test.com',
            'duration': '60',
            'date': '2024-01-15'
        }
    }
    
    processed = llm_service._post_process_entities(result)
    
    # Check that attendees string was converted to list
    assert isinstance(processed['entities']['attendees'], list)
    assert len(processed['entities']['attendees']) == 2
    
    # Check that duration was converted to int
    assert processed['entities']['duration'] == 60
