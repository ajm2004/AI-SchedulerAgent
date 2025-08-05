"""
Test user service functionality
"""

import pytest
from app.services import UserService
from app.models import User


def test_create_user(db_session):
    """Test user creation"""
    user_service = UserService(db_session)
    
    user = user_service.create_user(
        telegram_id=123456789,
        username="testuser",
        first_name="Test",
        last_name="User"
    )
    
    assert user.telegram_id == 123456789
    assert user.username == "testuser"
    assert user.first_name == "Test"
    assert user.last_name == "User"
    assert user.is_active is True


def test_get_user_by_telegram_id(db_session):
    """Test getting user by Telegram ID"""
    user_service = UserService(db_session)
    
    # Create user
    created_user = user_service.create_user(
        telegram_id=123456789,
        username="testuser"
    )
    
    # Get user
    retrieved_user = user_service.get_user_by_telegram_id(123456789)
    
    assert retrieved_user is not None
    assert retrieved_user.id == created_user.id
    assert retrieved_user.telegram_id == 123456789


def test_get_or_create_user_existing(db_session):
    """Test get_or_create with existing user"""
    user_service = UserService(db_session)
    
    # Create user
    created_user = user_service.create_user(telegram_id=123456789)
    
    # Get or create (should return existing)
    user = user_service.get_or_create_user(telegram_id=123456789)
    
    assert user.id == created_user.id


def test_get_or_create_user_new(db_session):
    """Test get_or_create with new user"""
    user_service = UserService(db_session)
    
    # Get or create (should create new)
    user = user_service.get_or_create_user(
        telegram_id=987654321,
        username="newuser"
    )
    
    assert user.telegram_id == 987654321
    assert user.username == "newuser"


def test_update_user(db_session):
    """Test user update"""
    user_service = UserService(db_session)
    
    # Create user
    user = user_service.create_user(telegram_id=123456789)
    
    # Update user
    updated_user = user_service.update_user(
        user,
        username="updated_username",
        first_name="Updated"
    )
    
    assert updated_user.username == "updated_username"
    assert updated_user.first_name == "Updated"


def test_deactivate_user(db_session):
    """Test user deactivation"""
    user_service = UserService(db_session)
    
    # Create user
    user = user_service.create_user(telegram_id=123456789)
    assert user.is_active is True
    
    # Deactivate user
    deactivated_user = user_service.deactivate_user(user)
    
    assert deactivated_user.is_active is False
