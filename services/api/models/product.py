from sqlalchemy import Column, String, Boolean, Numeric, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
import uuid
from database import Base

class Product(Base):
    __tablename__ = "products"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    store_id = Column(UUID(as_uuid=True), ForeignKey("stores.id"), nullable=False)
    name = Column(String, nullable=False)
    url = Column(String, nullable=False)
    sku = Column(String, nullable=False)
    category = Column(String)
    image_url = Column(String)
    current_price = Column(Numeric(10, 2))
    original_price = Column(Numeric(10, 2))
    currency = Column(String, default="USD")
    in_stock = Column(Boolean, default=True)
    last_scraped_at = Column(DateTime(timezone=True))
