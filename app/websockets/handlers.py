import uuid

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.database import get_session
from app.core.security import decode_token
from app.models.board import Board
from app.models.organization import OrgMember
from app.models.project import Project
from app.websockets.manager import manager

router = APIRouter()


@router.websocket("/ws/boards/{board_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    board_id: uuid.UUID,
    token: str = Query(...),
    session: AsyncSession = Depends(get_session),
):
    # Authenticate via token
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        await websocket.close(code=1008)
        return
    user_id = payload.get("sub")
    if not user_id:
        await websocket.close(code=1008)
        return

    user_id_str = str(user_id)

    board = await session.get(Board, board_id)
    if not board:
        await websocket.close(code=1008)
        return

    project = await session.get(Project, board.project_id)
    if not project:
        await websocket.close(code=1008)
        return

    member_result = await session.execute(
        select(OrgMember).where(
            OrgMember.org_id == project.org_id,
            OrgMember.user_id == user_id,
        )
    )
    if not member_result.scalars().first():
        await websocket.close(code=1008)
        return

    await manager.connect(board_id, user_id_str, websocket)

    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await manager.disconnect(board_id, user_id_str, websocket)
