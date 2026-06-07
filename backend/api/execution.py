from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, get_current_user
from backend.config import Settings, get_settings
from backend.execution.service import ExecutionService
from backend.schemas import ExecuteSignalRequest, TradeResponse
from database.session import get_db


router = APIRouter(tags=["execution"])


@router.post("/signals/{signal_id}/execute", response_model=TradeResponse)
def execute_signal(
    signal_id: int,
    payload: ExecuteSignalRequest,
    _: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TradeResponse:
    service = ExecutionService(settings=settings)
    trade = service.execute_manual(db=db, signal_id=signal_id, side=payload.side, quantity=payload.quantity)
    return TradeResponse.model_validate(trade)


@router.get("/trades", response_model=list[TradeResponse])
def list_trades(
    _: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[TradeResponse]:
    service = ExecutionService(settings=settings)
    return [TradeResponse.model_validate(trade) for trade in service.list_trades(db)]
