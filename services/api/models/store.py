from sqlalchemy import Column, String, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
import uuid
from database import Base

class Store(Base):
    __tablename__ = "stores"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    base_url = Column(String, nullable=False)
    scraper_module = Column(String, nullable=False)
    use_proxy = Column(Boolean, default=False)
    scrape_interval_min = Column(Integer, default=240)
    active = Column(Boolean, default=True)
