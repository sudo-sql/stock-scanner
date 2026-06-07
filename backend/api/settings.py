from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, get_current_user
from backend.scanner.service import get_execution_mode, set_execution_mode
from backend.schemas import ExecutionModeResponse, ExecutionModeUpdate
from database.session import get_db


router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/execution-mode", response_model=ExecutionModeResponse)
def read_execution_mode(
    _: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExecutionModeResponse:
    return ExecutionModeResponse(mode=get_execution_mode(db))


@router.put("/execution-mode", response_model=ExecutionModeResponse)
def update_execution_mode(
    payload: ExecutionModeUpdate,
    _: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExecutionModeResponse:
    return ExecutionModeResponse(mode=set_execution_mode(db, payload.mode))
