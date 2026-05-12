"""
routers/commentary.py — Commentary endpoints.
Mounted at /api/commentary in main.py.
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional

from services.commentary_store import get_comments, save_comment, add_reply

router = APIRouter()


class CommentSaveRequest(BaseModel):
    ru_id: str
    month: str
    author: str
    text: str


class ReplyRequest(BaseModel):
    comment_id: str
    author: str
    text: str


@router.get("/get")
async def get_commentary(
    ru_id: Optional[str] = Query(None, alias="ru_id"),
    month: Optional[str] = Query(None),
):
    """Get comments for a RU + month."""
    try:
        if not ru_id or not month:
            raise HTTPException(status_code=400, detail="ru_id and month are required")
        return get_comments(ru_id, month)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/save")
async def save_commentary(req: CommentSaveRequest):
    """Save a new comment."""
    try:
        comment = save_comment(req.ru_id, req.month, req.author, req.text)
        return comment
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/thread")
async def get_thread(
    ru_id: Optional[str] = Query(None),
    month: Optional[str] = Query(None),
):
    """Thread view: all comments for ru_id + month."""
    try:
        if not ru_id or not month:
            raise HTTPException(status_code=400, detail="ru_id and month are required")
        comments = get_comments(ru_id, month)
        return {"ru_id": ru_id, "month": month, "comments": comments, "count": len(comments)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reply")
async def reply(req: ReplyRequest):
    """Reply to an existing comment."""
    try:
        result = add_reply(req.comment_id, req.author, req.text)
        if result is None:
            raise HTTPException(status_code=404, detail="Comment not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
