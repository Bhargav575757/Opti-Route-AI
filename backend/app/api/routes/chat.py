from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.schemas.chat import ChatSessionCreate, ChatSessionResponse
from app.services.chat_service import chat_service
from app.models.user import User
from app.api.dependencies import get_current_user

router = APIRouter()

@router.post("/chat/sessions", response_model=ChatSessionResponse)
async def create_chat_session(
    payload: ChatSessionCreate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = chat_service.create_session(
        db, 
        user_id=current_user.id, 
        title=payload.title or "New Conversation",
        source=payload.source or "Playground Chat",
        test_status=payload.test_status,
    )
    return session

@router.get("/chat/sessions", response_model=List[ChatSessionResponse])
async def list_chat_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Strictly isolated: user only receives their own sessions
    sessions = chat_service.get_user_sessions(db, user_id=current_user.id)
    return sessions

@router.get("/chat/sessions/{session_id}", response_model=ChatSessionResponse)
async def get_chat_session(
    session_id: str, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = chat_service.get_session(db, session_id, user_id=current_user.id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Chat session not found or access denied."
        )
    return session

@router.delete("/chat/sessions/{session_id}")
async def delete_chat_session(
    session_id: str, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    success = chat_service.delete_session(db, session_id, user_id=current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Chat session not found or you do not have permission to delete it."
        )
    return {"status": "success", "message": "Conversation session deleted successfully."}
