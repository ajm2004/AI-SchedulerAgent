"""
Session management service for chat history and user context
"""

from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
import uuid
import json
import logging

from app.models import User, ChatSession, ChatMessage

logger = logging.getLogger(__name__)


class SessionService:
    """Service for managing user chat sessions and message history"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_or_create_session(self, user: User, telegram_chat_id: int) -> ChatSession:
        """Get existing active session or create new one"""
        # Look for active session
        session = self.db.query(ChatSession).filter(
            ChatSession.user_id == user.id,
            ChatSession.telegram_chat_id == telegram_chat_id,
            ChatSession.is_active == True
        ).first()
        
        if not session:
            # Create new session
            session_id = str(uuid.uuid4())
            session = ChatSession(
                user_id=user.id,
                telegram_chat_id=telegram_chat_id,
                session_id=session_id,
                is_active=True
            )
            self.db.add(session)
            self.db.commit()
            self.db.refresh(session)
            logger.info(f"Created new session {session_id} for user {user.id}")
        
        return session
    
    def add_message(
        self,
        session: ChatSession,
        message_type: str,
        content: str,
        telegram_message_id: Optional[int] = None,
        intent: Optional[str] = None,
        entities: Optional[Dict[str, Any]] = None
    ) -> ChatMessage:
        """Add a message to the session"""
        message = ChatMessage(
            session_id=session.id,
            message_type=message_type,  # 'user' or 'bot'
            content=content,
            telegram_message_id=telegram_message_id,
            intent=intent,
            entities=json.dumps(entities) if entities else None
        )
        
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        
        logger.debug(f"Added {message_type} message to session {session.session_id}")
        return message
    
    def get_session_history(self, session: ChatSession, limit: int = 20) -> List[ChatMessage]:
        """Get recent messages from a session"""
        messages = self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id
        ).order_by(ChatMessage.created_at.desc()).limit(limit).all()
        
        return list(reversed(messages))  # Return in chronological order
    
    def get_context_messages(self, session: ChatSession, limit: int = 10) -> List[str]:
        """Get recent messages as context strings for LLM"""
        messages = self.get_session_history(session, limit)
        
        context = []
        for msg in messages:
            prefix = "User" if msg.message_type == "user" else "Assistant"
            context.append(f"{prefix}: {msg.content}")
        
        return context
    
    def clear_session(self, session: ChatSession):
        """Clear all messages from a session"""
        self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id
        ).delete()
        self.db.commit()
        logger.info(f"Cleared session {session.session_id}")
    
    def end_session(self, session: ChatSession):
        """End a session (mark as inactive)"""
        session.is_active = False
        self.db.commit()
        logger.info(f"Ended session {session.session_id}")
    
    def get_user_sessions(self, user: User, active_only: bool = True) -> List[ChatSession]:
        """Get all sessions for a user"""
        query = self.db.query(ChatSession).filter(ChatSession.user_id == user.id)
        
        if active_only:
            query = query.filter(ChatSession.is_active == True)
        
        return query.order_by(ChatSession.created_at.desc()).all()
    
    def cleanup_old_sessions(self, days_old: int = 30):
        """Clean up old inactive sessions"""
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days_old)
        
        # Get old sessions
        old_sessions = self.db.query(ChatSession).filter(
            ChatSession.is_active == False,
            ChatSession.updated_at < cutoff_date
        ).all()
        
        for session in old_sessions:
            # Delete messages first
            self.db.query(ChatMessage).filter(
                ChatMessage.session_id == session.id
            ).delete()
            
            # Delete session
            self.db.delete(session)
        
        self.db.commit()
        logger.info(f"Cleaned up {len(old_sessions)} old sessions")
    
    def get_session_stats(self, session: ChatSession) -> Dict[str, Any]:
        """Get statistics for a session"""
        total_messages = self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id
        ).count()
        
        user_messages = self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id,
            ChatMessage.message_type == "user"
        ).count()
        
        bot_messages = self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id,
            ChatMessage.message_type == "bot"
        ).count()
        
        return {
            "session_id": session.session_id,
            "total_messages": total_messages,
            "user_messages": user_messages,
            "bot_messages": bot_messages,
            "is_active": session.is_active,
            "created_at": session.created_at,
            "updated_at": session.updated_at
        }
    
    def store_conflict_data(self, session: ChatSession, conflict_data: Dict[str, Any]):
        """Store conflict data in session data"""
        try:
            import json
            
            # Get existing session data or create new
            session_metadata = {}
            if session.session_data:
                session_metadata = json.loads(session.session_data)
            
            # Store conflict data
            session_metadata['conflict_data'] = conflict_data
            
            # Save back to session
            session.session_data = json.dumps(session_metadata)
            self.db.commit()
            
            logger.info(f"Stored conflict data for session {session.session_id}")
        except Exception as e:
            logger.error(f"Error storing conflict data: {e}")
    
    def get_conflict_data(self, session: ChatSession) -> Optional[Dict[str, Any]]:
        """Retrieve stored conflict data"""
        try:
            import json
            
            if session.session_data:
                session_metadata = json.loads(session.session_data)
                return session_metadata.get('conflict_data')
            return None
        except Exception as e:
            logger.error(f"Error retrieving conflict data: {e}")
            return None
    
    def clear_conflict_data(self, session: ChatSession):
        """Clear stored conflict data"""
        try:
            import json
            
            if session.session_data:
                session_metadata = json.loads(session.session_data)
                if 'conflict_data' in session_metadata:
                    del session_metadata['conflict_data']
                    session.session_data = json.dumps(session_metadata) if session_metadata else None
                    self.db.commit()
            
            logger.info(f"Cleared conflict data for session {session.session_id}")
        except Exception as e:
            logger.error(f"Error clearing conflict data: {e}")
