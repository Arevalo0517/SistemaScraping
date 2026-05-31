from sqlalchemy import Column, String, Boolean, Numeric, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
import uuid
from database import Base

class Coupon(Base):
    __tablename__ = "coupons"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    store_id = Column(UUID(as_uuid=True), ForeignKey("stores.id"), nullable=False)
    code = Column(String, nullable=False)
    description = Column(String)
    discount_type = Column(String, nullable=False)
    discount_value = Column(Numeric(10, 2), nullable=False)
    min_order = Column(Numeric(10, 2))
    expires_at = Column(DateTime(timezone=True))
    verified = Column(Boolean, default=False)
    found_at = Column(DateTime(timezone=True), server_default=func.now())
