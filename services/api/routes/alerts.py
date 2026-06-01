from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from database import get_db
from models.alert_log import AlertLog

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("")
def list_alerts(limit: int = 50, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = (
        db.query(AlertLog)
        .order_by(AlertLog.sent_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": str(r.id),
            "type": r.type,
            "product_id": str(r.product_id) if r.product_id else None,
            "coupon_id": str(r.coupon_id) if r.coupon_id else None,
            "message": r.message,
            "sent_via": r.sent_via,
            "sent_at": r.sent_at.isoformat() if r.sent_at else None,
        }
        for r in rows
    ]
