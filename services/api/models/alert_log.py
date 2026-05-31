from sqlalchemy import Column, String, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
import uuid
from database import Base

class AlertLog(Base):
    __tablename__ = "alerts_log"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(String, nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=True)
    coupon_id = Column(UUID(as_uuid=True), ForeignKey("coupons.id"), nullable=True)
    message = Column(String, nullable=False)
    sent_via = Column(String, default="telegram")
    sent_at = Column(DateTime(timezone=True), server_default=func.now())
