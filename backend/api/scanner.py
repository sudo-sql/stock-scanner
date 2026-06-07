from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, get_current_user
from backend.config import Settings, get_settings
from backend.scanner.service import ScannerService
from backend.schemas import ScanRequest, ScanResponse
from database.session import get_db


router = APIRouter(prefix="/scanner", tags=["scanner"])


@router.post("/run", response_model=ScanResponse)
def run_scanner(
    payload: ScanRequest | None = None,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ScanResponse:
    request = payload or ScanRequest()
    service = ScannerService(settings=settings)
    signals, excluded, execution_mode = service.run_scan(db=db, user_id=user.id, tickers=request.tickers)
    return ScanResponse(signals=signals, excluded=excluded, execution_mode=execution_mode)
