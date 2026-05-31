# PriceIntel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a price intelligence system that scrapes athletic wear stores (Nike, Adidas, Alo Yoga, Lululemon, On Cloud, New Balance, Under Armour), stores price history, detects drops, and sends Telegram alerts — with a Next.js dashboard and full Docker Compose deploy.

**Architecture:** FastAPI backend (Python) hosts both the REST API and APScheduler scraping jobs. Playwright scrapers handle JS-heavy sites; requests+BeautifulSoup handles simpler ones. All data persists in PostgreSQL. Next.js dashboard consumes the FastAPI REST API. Telegram bot sends push alerts.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL 16, APScheduler 3, Playwright, python-telegram-bot, Next.js 14, Recharts, Docker Compose, Nginx

**Spec:** `docs/superpowers/specs/2026-05-31-price-intel-scraping-design.md`

---

## File Map

```
SistemaScraping/
├── docker-compose.yml
├── .env.example
├── infra/
│   ├── nginx.conf
│   └── schema.sql
├── scripts/
│   └── seed_stores.py
├── services/
│   ├── api/                        # FastAPI + scrapers + scheduler (one container)
│   │   ├── Dockerfile
│   │   ├── requirements.txt
│   │   ├── main.py                 # FastAPI app + lifespan (starts scheduler)
│   │   ├── database.py             # SQLAlchemy engine + session
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── store.py
│   │   │   ├── product.py
│   │   │   ├── price_history.py
│   │   │   ├── watchlist.py
│   │   │   ├── coupon.py
│   │   │   └── alert_log.py
│   │   ├── schemas/                # Pydantic request/response shapes
│   │   │   ├── product.py
│   │   │   ├── watchlist.py
│   │   │   ├── coupon.py
│   │   │   └── stats.py
│   │   ├── routes/
│   │   │   ├── products.py         # GET /products, GET /products/{id}
│   │   │   ├── history.py          # GET /products/{id}/history
│   │   │   ├── watchlist.py        # CRUD /watchlist
│   │   │   ├── coupons.py          # GET /coupons
│   │   │   ├── alerts.py           # GET /alerts
│   │   │   └── stats.py            # GET /stats (dashboard home)
│   │   ├── scrapers/
│   │   │   ├── base.py             # BaseScraper + ScrapedProduct + ScrapedCoupon
│   │   │   ├── utils.py            # user-agent rotation, delays, retry
│   │   │   ├── proxy.py            # Decodo proxy manager
│   │   │   ├── alo_yoga.py
│   │   │   ├── on_cloud.py
│   │   │   ├── new_balance.py
│   │   │   ├── under_armour.py
│   │   │   ├── nike.py
│   │   │   ├── adidas.py
│   │   │   ├── lululemon.py
│   │   │   └── retailmenot.py
│   │   ├── alert_engine.py         # Price drop + historic low detection
│   │   ├── telegram_bot.py         # Send alerts + bot command handlers
│   │   └── scheduler.py            # APScheduler job definitions
│   └── dashboard/
│       ├── Dockerfile
│       ├── package.json
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── page.tsx             # Home: stats + recent drops
│       │   ├── watchlist/page.tsx
│       │   ├── products/page.tsx
│       │   ├── products/[id]/page.tsx
│       │   ├── coupons/page.tsx
│       │   └── alerts/page.tsx
│       ├── components/
│       │   ├── StatsBar.tsx
│       │   ├── ProductCard.tsx
│       │   ├── PriceHistoryChart.tsx
│       │   ├── WatchlistForm.tsx
│       │   └── CouponCard.tsx
│       └── lib/
│           └── api.ts               # Typed API client
└── tests/
    ├── conftest.py                  # pytest fixtures: test DB, test client
    ├── test_alert_engine.py
    ├── test_scrapers/
    │   ├── test_base.py
    │   ├── test_utils.py
    │   └── test_alo_yoga.py         # Representative scraper test
    └── test_routes/
        ├── test_products.py
        ├── test_watchlist.py
        ├── test_coupons.py
        └── test_stats.py
```

---

## Phase 1: Project Foundation

### Task 1: Docker Compose + environment skeleton

**Files:**
- Create: `docker-compose.yml`
- Create: `.env.example`
- Create: `services/api/Dockerfile`
- Create: `services/api/requirements.txt`
- Create: `services/dashboard/Dockerfile`

- [ ] **Step 1: Create `.env.example`**

```bash
# .env.example
DATABASE_URL=postgresql://priceintel:priceintel@db:5432/priceintel
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
DECODO_PROXY_URL=
DECODO_USERNAME=
DECODO_PASSWORD=
DASHBOARD_AUTH_USER=admin
DASHBOARD_AUTH_PASS=changeme
```

- [ ] **Step 2: Create `docker-compose.yml`**

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: priceintel
      POSTGRES_USER: priceintel
      POSTGRES_PASSWORD: priceintel
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./infra/schema.sql:/docker-entrypoint-initdb.d/schema.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U priceintel"]
      interval: 5s
      retries: 5

  api:
    build: ./services/api
    env_file: .env
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "8000:8000"
    volumes:
      - ./services/api:/app

  dashboard:
    build: ./services/dashboard
    env_file: .env
    ports:
      - "3000:3000"

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./infra/nginx.conf:/etc/nginx/conf.d/default.conf
    depends_on:
      - api
      - dashboard

volumes:
  postgres_data:
```

- [ ] **Step 3: Create `services/api/requirements.txt`**

```
fastapi==0.111.0
uvicorn[standard]==0.29.0
sqlalchemy==2.0.30
psycopg2-binary==2.9.9
pydantic-settings==2.2.1
apscheduler==3.10.4
playwright==1.44.0
requests==2.31.0
beautifulsoup4==4.12.3
python-telegram-bot==21.3
httpx==0.27.0
pytest==8.2.0
pytest-asyncio==0.23.6
pytest-postgresql==6.0.0
```

- [ ] **Step 4: Create `services/api/Dockerfile`**

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN playwright install chromium --with-deps
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 5: Create `services/dashboard/Dockerfile`**

```dockerfile
FROM node:20-alpine AS base
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build
CMD ["npm", "start"]
```

- [ ] **Step 6: Verify Docker Compose parses correctly**

```bash
docker compose config --quiet
```
Expected: no errors printed.

- [ ] **Step 7: Commit**

```bash
git add docker-compose.yml .env.example services/api/Dockerfile services/api/requirements.txt services/dashboard/Dockerfile
git commit -m "feat: project foundation — Docker Compose + env skeleton"
```

---

### Task 2: PostgreSQL schema

**Files:**
- Create: `infra/schema.sql`

- [ ] **Step 1: Write `infra/schema.sql`**

```sql
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE stores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    base_url TEXT NOT NULL,
    scraper_module TEXT NOT NULL,  -- e.g. 'scrapers.nike', loaded via importlib
    use_proxy BOOLEAN NOT NULL DEFAULT FALSE,
    scrape_interval_min INT NOT NULL DEFAULT 240,  -- category scrape interval
    active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    store_id UUID NOT NULL REFERENCES stores(id),
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    sku TEXT NOT NULL,
    category TEXT,
    image_url TEXT,
    current_price NUMERIC(10,2),
    original_price NUMERIC(10,2),
    currency TEXT NOT NULL DEFAULT 'USD',
    in_stock BOOLEAN NOT NULL DEFAULT TRUE,
    last_scraped_at TIMESTAMPTZ,
    CONSTRAINT products_store_sku_unique UNIQUE (store_id, sku)
);

CREATE TABLE price_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID NOT NULL REFERENCES products(id),
    price NUMERIC(10,2) NOT NULL,
    original_price NUMERIC(10,2),
    discount_pct NUMERIC(5,2),
    in_stock BOOLEAN NOT NULL DEFAULT TRUE,
    scraped_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_price_history_product_time ON price_history(product_id, scraped_at DESC);

CREATE TABLE watchlist (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID NOT NULL REFERENCES products(id),
    target_price NUMERIC(10,2),
    alert_on_drop_pct NUMERIC(5,2),
    alert_on_historic_low BOOLEAN NOT NULL DEFAULT TRUE,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT watchlist_product_unique UNIQUE (product_id)
);

CREATE TABLE coupons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    store_id UUID NOT NULL REFERENCES stores(id),
    code TEXT NOT NULL,
    description TEXT,
    discount_type TEXT NOT NULL CHECK (discount_type IN ('percent', 'fixed')),
    discount_value NUMERIC(10,2) NOT NULL,
    min_order NUMERIC(10,2),
    expires_at TIMESTAMPTZ,
    verified BOOLEAN NOT NULL DEFAULT FALSE,
    found_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE alerts_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    type TEXT NOT NULL CHECK (type IN ('price_drop', 'coupon', 'historic_low')),
    product_id UUID REFERENCES products(id),
    coupon_id UUID REFERENCES coupons(id),
    message TEXT NOT NULL,
    sent_via TEXT NOT NULL DEFAULT 'telegram',
    sent_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

- [ ] **Step 2: Verify schema applies cleanly**

```bash
docker compose up -d db
docker compose exec db psql -U priceintel -d priceintel -c "\dt"
```
Expected: 6 tables listed (stores, products, price_history, watchlist, coupons, alerts_log).

- [ ] **Step 3: Commit**

```bash
git add infra/schema.sql
git commit -m "feat: postgresql schema with all 6 tables and constraints"
```

---

### Task 3: FastAPI app skeleton + SQLAlchemy + DB connection

**Files:**
- Create: `services/api/database.py`
- Create: `services/api/models/__init__.py` + one model per table
- Create: `services/api/main.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Write `services/api/database.py`**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
import os

DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 2: Write SQLAlchemy models**

Create `services/api/models/store.py`:
```python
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
```

Create `services/api/models/product.py`:
```python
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
```

Create `services/api/models/price_history.py`:
```python
from sqlalchemy import Column, Boolean, Numeric, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
import uuid
from database import Base

class PriceHistory(Base):
    __tablename__ = "price_history"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    original_price = Column(Numeric(10, 2))
    discount_pct = Column(Numeric(5, 2))
    in_stock = Column(Boolean, default=True)
    scraped_at = Column(DateTime(timezone=True), server_default=func.now())
```

Create `services/api/models/watchlist.py`:
```python
from sqlalchemy import Column, Boolean, Numeric, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
import uuid
from database import Base

class Watchlist(Base):
    __tablename__ = "watchlist"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False, unique=True)
    target_price = Column(Numeric(10, 2))
    alert_on_drop_pct = Column(Numeric(5, 2))
    alert_on_historic_low = Column(Boolean, default=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

Create `services/api/models/coupon.py`:
```python
from sqlalchemy import Column, String, Boolean, Numeric, ForeignKey, DateTime, func, CheckConstraint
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
```

Create `services/api/models/alert_log.py`:
```python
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
```

Create `services/api/models/__init__.py`:
```python
from .store import Store
from .product import Product
from .price_history import PriceHistory
from .watchlist import Watchlist
from .coupon import Coupon
from .alert_log import AlertLog
```

- [ ] **Step 3: Write `services/api/main.py`**

```python
from fastapi import FastAPI
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Scheduler starts here in Phase 5
    yield

app = FastAPI(title="PriceIntel API", lifespan=lifespan)

@app.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 4: Write `tests/conftest.py`**

> **Note:** Tests require a real PostgreSQL instance because the models use `UUID(as_uuid=True)` (PostgreSQL dialect) and `repository.py` uses PostgreSQL-specific upsert syntax. Use `pytest-postgresql` to spin up a temporary PostgreSQL process, or set `TEST_DATABASE_URL` to a local dev database.

```python
import pytest
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/api"))

from database import Base, get_db
from main import app

# Requires a running PostgreSQL. Set TEST_DATABASE_URL in your shell, or
# use the docker-compose db service: TEST_DATABASE_URL=postgresql://priceintel:priceintel@localhost:5432/priceintel_test
TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://priceintel:priceintel@localhost:5432/priceintel_test"
)

@pytest.fixture(scope="session")
def db_engine():
    engine = create_engine(TEST_DB_URL)
    # Ensure pgcrypto extension exists (required for gen_random_uuid)
    with engine.connect() as conn:
        conn.execute(text('CREATE EXTENSION IF NOT EXISTS "pgcrypto"'))
        conn.commit()
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()

@pytest.fixture
def db(db_engine):
    TestingSession = sessionmaker(bind=db_engine)
    session = TestingSession()
    yield session
    session.rollback()
    session.close()

@pytest.fixture
def client(db):
    def override_get_db():
        yield db
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
```

> **Running tests locally:** `docker compose up -d db` first, then `TEST_DATABASE_URL=postgresql://priceintel:priceintel@localhost:5432/priceintel_test pytest tests/ -v`

- [ ] **Step 5: Write health check test**

Create `tests/test_health.py`:
```python
def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 6: Run test**

```bash
cd /path/to/SistemaScraping
pytest tests/test_health.py -v
```
Expected: `PASSED`

- [ ] **Step 7: Commit**

```bash
git add services/api/ tests/
git commit -m "feat: FastAPI skeleton + SQLAlchemy models + test setup"
```

---

## Phase 2: Scraper Engine

### Task 4: BaseScraper interface + data models

**Files:**
- Create: `services/api/scrapers/base.py`
- Create: `tests/test_scrapers/test_base.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_scrapers/test_base.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
from scrapers.base import BaseScraper, ScrapedProduct, ScrapedCoupon

def test_scraped_product_requires_sku():
    p = ScrapedProduct(name="Nike Air Max", url="https://nike.com/x", sku="AM270-001",
                       current_price=89.00, currency="USD")
    assert p.sku == "AM270-001"

def test_base_scraper_is_abstract():
    class Concrete(BaseScraper):
        store_name = "Test"
    c = Concrete()
    assert c.scrape_category("https://example.com") == []
    assert c.scrape_coupons() == []
```

- [ ] **Step 2: Run test — expect FAIL**

```bash
pytest tests/test_scrapers/test_base.py -v
```
Expected: `ImportError` or `ModuleNotFoundError`

- [ ] **Step 3: Create `services/api/scrapers/base.py`**

```python
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

@dataclass
class ScrapedProduct:
    name: str
    url: str
    sku: str
    current_price: float
    currency: str = "USD"
    original_price: Optional[float] = None
    category: Optional[str] = None
    image_url: Optional[str] = None
    in_stock: bool = True

    @property
    def discount_pct(self) -> Optional[float]:
        if self.original_price and self.original_price > 0:
            return round((1 - self.current_price / self.original_price) * 100, 2)
        return None

@dataclass
class ScrapedCoupon:
    code: str
    description: str
    discount_type: str  # 'percent' or 'fixed'
    discount_value: float
    min_order: Optional[float] = None
    expires_at: Optional[datetime] = None

class BaseScraper:
    store_name: str = ""
    use_playwright: bool = False
    use_proxy: bool = False

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        return []

    def scrape_product(self, url: str) -> Optional[ScrapedProduct]:
        return None

    def scrape_coupons(self) -> list[ScrapedCoupon]:
        return []
```

- [ ] **Step 4: Run test — expect PASS**

```bash
pytest tests/test_scrapers/test_base.py -v
```
Expected: `PASSED`

- [ ] **Step 5: Commit**

```bash
git add services/api/scrapers/base.py tests/test_scrapers/
git commit -m "feat: BaseScraper interface + ScrapedProduct + ScrapedCoupon dataclasses"
```

---

### Task 5: Anti-bot utilities (user-agent rotation, delays, retry)

**Files:**
- Create: `services/api/scrapers/utils.py`
- Create: `tests/test_scrapers/test_utils.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_scrapers/test_utils.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
from scrapers.utils import random_user_agent, random_delay, with_retry

def test_random_user_agent_returns_string():
    ua = random_user_agent()
    assert isinstance(ua, str)
    assert len(ua) > 20

def test_random_delay_within_bounds():
    import time
    start = time.time()
    random_delay(min_s=0.01, max_s=0.05)
    elapsed = time.time() - start
    assert 0.01 <= elapsed <= 0.1  # slight buffer

def test_with_retry_succeeds_on_first_try():
    call_count = {"n": 0}
    def fn():
        call_count["n"] += 1
        return "ok"
    result = with_retry(fn, retries=3)
    assert result == "ok"
    assert call_count["n"] == 1

def test_with_retry_retries_on_exception():
    call_count = {"n": 0}
    def fn():
        call_count["n"] += 1
        if call_count["n"] < 3:
            raise ValueError("fail")
        return "ok"
    result = with_retry(fn, retries=3, backoff_base=0.01)
    assert result == "ok"
    assert call_count["n"] == 3

def test_with_retry_raises_after_max():
    def fn():
        raise ValueError("always fails")
    import pytest
    with pytest.raises(ValueError):
        with_retry(fn, retries=2, backoff_base=0.01)
```

- [ ] **Step 2: Run — expect FAIL**

```bash
pytest tests/test_scrapers/test_utils.py -v
```

- [ ] **Step 3: Implement `services/api/scrapers/utils.py`**

```python
import random
import time
from typing import TypeVar, Callable

T = TypeVar("T")

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.6367.82 Mobile Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 Edg/123.0.0.0",
]

def random_user_agent() -> str:
    return random.choice(_USER_AGENTS)

def random_delay(min_s: float = 2.0, max_s: float = 8.0) -> None:
    time.sleep(random.uniform(min_s, max_s))

def with_retry(fn: Callable[[], T], retries: int = 3, backoff_base: float = 2.0) -> T:
    last_exc = None
    for attempt in range(retries):
        try:
            return fn()
        except Exception as e:
            last_exc = e
            if attempt < retries - 1:
                time.sleep(backoff_base * (2 ** attempt))
    raise last_exc
```

- [ ] **Step 4: Run — expect PASS**

```bash
pytest tests/test_scrapers/test_utils.py -v
```

- [ ] **Step 5: Commit**

```bash
git add services/api/scrapers/utils.py tests/test_scrapers/test_utils.py
git commit -m "feat: anti-bot utils — user-agent rotation, delays, retry with backoff"
```

---

### Task 6: ProxyManager (Decodo)

**Files:**
- Create: `services/api/scrapers/proxy.py`

- [ ] **Step 1: Create `services/api/scrapers/proxy.py`**

```python
import os
from typing import Optional

class ProxyManager:
    """Wraps Decodo residential proxies. Returns None if not configured."""

    def __init__(self):
        self._url = os.getenv("DECODO_PROXY_URL")
        self._user = os.getenv("DECODO_USERNAME")
        self._pass = os.getenv("DECODO_PASSWORD")

    @property
    def enabled(self) -> bool:
        return bool(self._url and self._user and self._pass)

    def get_requests_proxies(self) -> Optional[dict]:
        if not self.enabled:
            return None
        proxy = f"http://{self._user}:{self._pass}@{self._url}"
        return {"http": proxy, "https": proxy}

    def get_playwright_proxy(self) -> Optional[dict]:
        if not self.enabled:
            return None
        return {
            "server": f"http://{self._url}",
            "username": self._user,
            "password": self._pass,
        }

proxy_manager = ProxyManager()
```

- [ ] **Step 2: Commit**

```bash
git add services/api/scrapers/proxy.py
git commit -m "feat: Decodo proxy manager (optional — no-op when not configured)"
```

---

### Task 7: Alo Yoga scraper (requests + BeautifulSoup)

This is the reference implementation for simple scrapers. The others follow the same pattern.

**Files:**
- Create: `services/api/scrapers/alo_yoga.py`
- Create: `tests/test_scrapers/test_alo_yoga.py`

- [ ] **Step 1: Write failing test with mocked HTTP**

```python
# tests/test_scrapers/test_alo_yoga.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
from unittest.mock import patch, MagicMock
from scrapers.alo_yoga import AloYogaScraper

SALE_PAGE_HTML = """
<html><body>
  <div class="product-tile">
    <a class="product-tile__link" href="/products/high-waist-airlift-legging">
      <div class="product-tile__name">High-Waist Airlift Legging</div>
      <span class="product-tile__price--sale">$74.00</span>
      <span class="product-tile__price--original">$98.00</span>
      <div data-sku="LEGG-001"></div>
      <img src="https://cdn.aloyoga.com/legging.jpg">
    </a>
  </div>
</html>"""

def test_scrape_category_returns_products():
    scraper = AloYogaScraper()
    with patch("scrapers.alo_yoga.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = SALE_PAGE_HTML
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        products = scraper.scrape_category("https://www.aloyoga.com/collections/sale")
    assert len(products) == 1
    assert products[0].name == "High-Waist Airlift Legging"
    assert products[0].current_price == 74.00
    assert products[0].original_price == 98.00
    assert products[0].sku == "LEGG-001"

def test_scraper_metadata():
    s = AloYogaScraper()
    assert s.store_name == "Alo Yoga"
    assert s.use_playwright is False
    assert s.use_proxy is False
```

- [ ] **Step 2: Run — expect FAIL**

```bash
pytest tests/test_scrapers/test_alo_yoga.py -v
```

- [ ] **Step 3: Implement `services/api/scrapers/alo_yoga.py`**

```python
import requests
from bs4 import BeautifulSoup
from .base import BaseScraper, ScrapedProduct
from .utils import random_user_agent, random_delay, with_retry

class AloYogaScraper(BaseScraper):
    store_name = "Alo Yoga"
    use_playwright = False
    use_proxy = False
    _base = "https://www.aloyoga.com"

    def _get(self, url: str) -> BeautifulSoup:
        def fetch():
            resp = requests.get(url, headers={"User-Agent": random_user_agent()}, timeout=15)
            resp.raise_for_status()
            return BeautifulSoup(resp.text, "html.parser")
        return with_retry(fetch)

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        random_delay(1.0, 3.0)
        soup = self._get(url)
        products = []
        for tile in soup.select(".product-tile"):
            try:
                link = tile.select_one(".product-tile__link")
                name = tile.select_one(".product-tile__name")
                sale = tile.select_one(".product-tile__price--sale")
                orig = tile.select_one(".product-tile__price--original")
                sku_el = tile.select_one("[data-sku]")
                img = tile.select_one("img")
                if not (link and name and sale and sku_el):
                    continue
                products.append(ScrapedProduct(
                    name=name.get_text(strip=True),
                    url=self._base + link["href"],
                    sku=sku_el["data-sku"],
                    current_price=float(sale.get_text(strip=True).replace("$", "").replace(",", "")),
                    original_price=float(orig.get_text(strip=True).replace("$", "").replace(",", "")) if orig else None,
                    category="sale",
                    image_url=img.get("src") if img else None,
                ))
            except (ValueError, KeyError):
                continue
        return products
```

- [ ] **Step 4: Run — expect PASS**

```bash
pytest tests/test_scrapers/test_alo_yoga.py -v
```

- [ ] **Step 5: Commit**

```bash
git add services/api/scrapers/alo_yoga.py tests/test_scrapers/test_alo_yoga.py
git commit -m "feat: Alo Yoga scraper (requests + BeautifulSoup)"
```

---

### Task 8: Remaining simple scrapers (On Cloud, New Balance, Under Armour)

**Files:**
- Create: `services/api/scrapers/on_cloud.py`
- Create: `services/api/scrapers/new_balance.py`
- Create: `services/api/scrapers/under_armour.py`

Each follows the same pattern as AloYogaScraper. The selectors will need to be determined by inspecting the actual sites' HTML. Template for each:

```python
# services/api/scrapers/on_cloud.py
import requests
from bs4 import BeautifulSoup
from .base import BaseScraper, ScrapedProduct
from .utils import random_user_agent, random_delay, with_retry

class OnCloudScraper(BaseScraper):
    store_name = "On Cloud"
    use_playwright = False
    use_proxy = False
    _base = "https://www.on-running.com"

    def _get(self, url: str) -> BeautifulSoup:
        def fetch():
            resp = requests.get(url, headers={"User-Agent": random_user_agent()}, timeout=15)
            resp.raise_for_status()
            return BeautifulSoup(resp.text, "html.parser")
        return with_retry(fetch)

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        random_delay(1.0, 4.0)
        soup = self._get(url)
        products = []
        # TODO: inspect on-running.com sale page selectors and implement
        # Pattern: find product cards, extract name/price/sku/url/image
        return products
```

> **Implementation note:** Before implementing each scraper's `scrape_category`, open the sale/clearance page of each store in Chrome DevTools (F12 → Elements) and identify the CSS selectors for product tiles, prices, SKUs, and image URLs. Each store uses different class names. The pattern from `alo_yoga.py` is the same — only the selectors differ.

- [ ] **Step 1: Create stub scrapers for On Cloud, New Balance, Under Armour** (returning empty list)
- [ ] **Step 2: Implement On Cloud selectors after inspecting the site**
- [ ] **Step 3: Implement New Balance selectors**
- [ ] **Step 4: Implement Under Armour selectors**
- [ ] **Step 5: Commit**

```bash
git add services/api/scrapers/on_cloud.py services/api/scrapers/new_balance.py services/api/scrapers/under_armour.py
git commit -m "feat: On Cloud, New Balance, Under Armour scrapers"
```

---

### Task 9: Nike scraper (Playwright + Decodo proxy)

Nike uses Akamai bot protection. Playwright + residential proxy is required.

**Files:**
- Create: `services/api/scrapers/nike.py`

- [ ] **Step 1: Write test with mocked Playwright**

```python
# tests/test_scrapers/test_nike.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
from unittest.mock import patch, MagicMock
from scrapers.nike import NikeScraper

def test_scraper_metadata():
    s = NikeScraper()
    assert s.store_name == "Nike"
    assert s.use_playwright is True
    assert s.use_proxy is True

def test_scrape_category_returns_list_on_empty_page():
    scraper = NikeScraper()
    with patch("scrapers.nike.sync_playwright") as mock_pw:
        mock_browser = MagicMock()
        mock_context = MagicMock()
        mock_page = MagicMock()
        mock_pw.return_value.__enter__.return_value.chromium.launch.return_value = mock_browser
        mock_browser.new_context.return_value = mock_context
        mock_context.new_page.return_value = mock_page
        mock_page.query_selector_all.return_value = []
        result = scraper.scrape_category("https://www.nike.com/w/sale")
    assert isinstance(result, list)
```

- [ ] **Step 2: Implement `services/api/scrapers/nike.py`**

```python
from playwright.sync_api import sync_playwright
from .base import BaseScraper, ScrapedProduct
from .proxy import proxy_manager
from .utils import random_user_agent, random_delay, with_retry

class NikeScraper(BaseScraper):
    store_name = "Nike"
    use_playwright = True
    use_proxy = True

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        def run():
            with sync_playwright() as p:
                launch_args = {"headless": True, "args": ["--no-sandbox"]}
                browser = p.chromium.launch(**launch_args)
                context_args = {
                    "user_agent": random_user_agent(),
                    "viewport": {"width": 1280, "height": 800},
                }
                if proxy_manager.enabled:
                    context_args["proxy"] = proxy_manager.get_playwright_proxy()
                ctx = browser.new_context(**context_args)
                page = ctx.new_page()
                # Stealth: hide webdriver property
                page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                page.goto(url, wait_until="networkidle", timeout=30000)
                random_delay(2.0, 5.0)
                products = []
                # TODO: inspect nike.com/w/sale — find product card selectors
                # Nike typically renders JSON in __NEXT_DATA__ script tag — parse that
                # instead of CSS selectors for reliability
                cards = page.query_selector_all("[data-testid='product-card']")
                for card in cards:
                    try:
                        name_el = card.query_selector("[data-testid='product-card__title']")
                        price_el = card.query_selector("[data-testid='product-price']")
                        link_el = card.query_selector("a")
                        img_el = card.query_selector("img")
                        if not (name_el and price_el and link_el):
                            continue
                        price_text = price_el.inner_text().replace("$", "").replace(",", "").strip()
                        products.append(ScrapedProduct(
                            name=name_el.inner_text(strip=True),
                            url="https://www.nike.com" + link_el.get_attribute("href"),
                            sku=link_el.get_attribute("href").split("/")[-1],
                            current_price=float(price_text.split()[0]),
                            image_url=img_el.get_attribute("src") if img_el else None,
                            category="sale",
                        ))
                    except (ValueError, TypeError):
                        continue
                browser.close()
                return products
        return with_retry(run, retries=3, backoff_base=5.0)
```

- [ ] **Step 3: Run test**

```bash
pytest tests/test_scrapers/test_nike.py -v
```

- [ ] **Step 4: Commit**

```bash
git add services/api/scrapers/nike.py tests/test_scrapers/test_nike.py
git commit -m "feat: Nike scraper (Playwright + Decodo proxy)"
```

---

### Task 10: Adidas + Lululemon scrapers (Playwright)

Same pattern as Nike. Both need Playwright; Adidas and Lululemon also use heavy JS rendering.

- [ ] **Step 1: Create `services/api/scrapers/adidas.py`** — same structure as `nike.py`, different selectors
- [ ] **Step 2: Create `services/api/scrapers/lululemon.py`** — same structure, lululemon selectors
- [ ] **Step 3: Inspect actual sites to fill in correct selectors**
- [ ] **Step 4: Commit**

```bash
git add services/api/scrapers/adidas.py services/api/scrapers/lululemon.py
git commit -m "feat: Adidas and Lululemon Playwright scrapers"
```

---

### Task 11: RetailMeNot coupon scraper

**Files:**
- Create: `services/api/scrapers/retailmenot.py`

- [ ] **Step 1: Create `services/api/scrapers/retailmenot.py`**

```python
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from .base import BaseScraper, ScrapedProduct, ScrapedCoupon
from .utils import random_user_agent, random_delay, with_retry

BRAND_PAGES = {
    "nike": "https://www.retailmenot.com/view/nike.com",
    "adidas": "https://www.retailmenot.com/view/adidas.com",
    "lululemon": "https://www.retailmenot.com/view/lululemon.com",
    "alo_yoga": "https://www.retailmenot.com/view/aloyoga.com",
}

class RetailMeNotScraper(BaseScraper):
    store_name = "RetailMeNot"
    use_playwright = False
    use_proxy = False

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        return []  # coupon-only source

    def scrape_coupons(self) -> list[ScrapedCoupon]:
        coupons = []
        for brand, url in BRAND_PAGES.items():
            random_delay(1.0, 3.0)
            try:
                resp = requests.get(url, headers={"User-Agent": random_user_agent()}, timeout=15)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")
                # TODO: inspect retailmenot.com coupon card selectors and fill in
                # Pattern: find coupon cards, extract code, description, discount
            except Exception:
                continue
        return coupons
```

- [ ] **Step 2: Inspect RetailMeNot HTML and fill in selectors**
- [ ] **Step 3: Commit**

```bash
git add services/api/scrapers/retailmenot.py
git commit -m "feat: RetailMeNot coupon scraper"
```

---

## Phase 3: Data Persistence Layer

### Task 12: Product repository (upsert + price history write)

This is the critical piece that saves scraped data to PostgreSQL.

**Files:**
- Create: `services/api/repository.py`
- Create: `tests/test_repository.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_repository.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/api"))
from repository import upsert_product, record_price_if_changed
from scrapers.base import ScrapedProduct
import uuid

STORE_ID = str(uuid.uuid4())

def make_product(price=100.0, in_stock=True):
    return ScrapedProduct(name="Test Shoe", url="https://example.com/shoe",
                          sku="TEST-001", current_price=price, in_stock=in_stock)

def test_upsert_creates_product(db):
    p = make_product()
    product = upsert_product(db, store_id=STORE_ID, scraped=p)
    assert product.sku == "TEST-001"
    assert float(product.current_price) == 100.0

def test_upsert_updates_existing_product(db):
    p1 = make_product(price=100.0)
    upsert_product(db, store_id=STORE_ID, scraped=p1)
    p2 = make_product(price=80.0)
    product = upsert_product(db, store_id=STORE_ID, scraped=p2)
    assert float(product.current_price) == 80.0

def test_price_history_only_written_on_change(db):
    from models.price_history import PriceHistory
    p = make_product(price=100.0)
    product = upsert_product(db, store_id=STORE_ID, scraped=p)
    record_price_if_changed(db, product, p)
    record_price_if_changed(db, product, p)  # same price, no new row
    count = db.query(PriceHistory).filter_by(product_id=product.id).count()
    assert count == 1

def test_price_history_written_when_price_changes(db):
    from models.price_history import PriceHistory
    p1 = make_product(price=100.0)
    product = upsert_product(db, store_id=STORE_ID, scraped=p1)
    record_price_if_changed(db, product, p1)
    p2 = make_product(price=80.0)
    product = upsert_product(db, store_id=STORE_ID, scraped=p2)
    record_price_if_changed(db, product, p2)
    count = db.query(PriceHistory).filter_by(product_id=product.id).count()
    assert count == 2
```

- [ ] **Step 2: Run — expect FAIL**

```bash
pytest tests/test_repository.py -v
```

- [ ] **Step 3: Implement `services/api/repository.py`**

```python
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert
from models.product import Product
from models.price_history import PriceHistory
from scrapers.base import ScrapedProduct

def upsert_product(db: Session, store_id: str, scraped: ScrapedProduct) -> Product:
    existing = db.query(Product).filter_by(store_id=store_id, sku=scraped.sku).first()
    if existing:
        existing.name = scraped.name
        existing.url = scraped.url
        existing.current_price = scraped.current_price
        existing.original_price = scraped.original_price
        existing.in_stock = scraped.in_stock
        existing.image_url = scraped.image_url
        existing.last_scraped_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(existing)
        return existing
    else:
        product = Product(
            store_id=store_id, name=scraped.name, url=scraped.url,
            sku=scraped.sku, category=scraped.category,
            image_url=scraped.image_url, current_price=scraped.current_price,
            original_price=scraped.original_price, currency=scraped.currency,
            in_stock=scraped.in_stock, last_scraped_at=datetime.now(timezone.utc),
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return product

def record_price_if_changed(db: Session, product: Product, scraped: ScrapedProduct) -> bool:
    last = (db.query(PriceHistory)
            .filter_by(product_id=product.id)
            .order_by(PriceHistory.scraped_at.desc())
            .first())
    price_changed = last is None or float(last.price) != scraped.current_price
    stock_changed = last is not None and last.in_stock != scraped.in_stock
    if not (price_changed or stock_changed):
        return False
    discount = scraped.discount_pct
    entry = PriceHistory(
        product_id=product.id, price=scraped.current_price,
        original_price=scraped.original_price, discount_pct=discount,
        in_stock=scraped.in_stock,
    )
    db.add(entry)
    db.commit()
    return True
```

- [ ] **Step 4: Run — expect PASS**

```bash
pytest tests/test_repository.py -v
```

- [ ] **Step 5: Commit**

```bash
git add services/api/repository.py tests/test_repository.py
git commit -m "feat: product repository — upsert + price history write-on-change"
```

---

## Phase 4: Backend API Routes

### Task 13: Products + price history API routes

**Files:**
- Create: `services/api/routes/products.py`
- Create: `services/api/routes/history.py`
- Create: `services/api/schemas/product.py`
- Modify: `services/api/main.py`
- Create: `tests/test_routes/test_products.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_routes/test_products.py
import uuid

def make_store(db):
    from models.store import Store
    s = Store(name="Test Store", base_url="https://example.com",
              scraper_module="scrapers.test")
    db.add(s); db.commit(); db.refresh(s)
    return s

def make_product(db, store_id):
    from models.product import Product
    p = Product(store_id=store_id, name="Test Shoe", url="https://example.com/shoe",
                sku="TEST-001", current_price=99.99, currency="USD")
    db.add(p); db.commit(); db.refresh(p)
    return p

def test_list_products_empty(client):
    resp = client.get("/products")
    assert resp.status_code == 200
    assert resp.json() == []

def test_list_products_returns_products(client, db):
    store = make_store(db)
    make_product(db, store.id)
    resp = client.get("/products")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["sku"] == "TEST-001"

def test_get_product_not_found(client):
    resp = client.get(f"/products/{uuid.uuid4()}")
    assert resp.status_code == 404

def test_get_product_by_id(client, db):
    store = make_store(db)
    product = make_product(db, store.id)
    resp = client.get(f"/products/{product.id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test Shoe"
```

- [ ] **Step 2: Run — expect FAIL**

```bash
pytest tests/test_routes/test_products.py -v
```

- [ ] **Step 3: Create `services/api/schemas/product.py`**

```python
from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime

class ProductOut(BaseModel):
    id: UUID
    store_id: UUID
    name: str
    url: str
    sku: str
    category: Optional[str]
    image_url: Optional[str]
    current_price: Optional[float]
    original_price: Optional[float]
    currency: str
    in_stock: bool
    last_scraped_at: Optional[datetime]
    class Config: from_attributes = True

class PriceHistoryOut(BaseModel):
    id: UUID
    product_id: UUID
    price: float
    original_price: Optional[float]
    discount_pct: Optional[float]
    in_stock: bool
    scraped_at: datetime
    class Config: from_attributes = True
```

- [ ] **Step 4: Create `services/api/routes/products.py`**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from database import get_db
from models.product import Product
from models.price_history import PriceHistory
from schemas.product import ProductOut, PriceHistoryOut

router = APIRouter(prefix="/products", tags=["products"])

@router.get("", response_model=list[ProductOut])
def list_products(store_id: UUID | None = None, db: Session = Depends(get_db)):
    q = db.query(Product)
    if store_id:
        q = q.filter(Product.store_id == store_id)
    return q.order_by(Product.name).all()

@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: UUID, db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    return p

@router.get("/{product_id}/history", response_model=list[PriceHistoryOut])
def get_price_history(product_id: UUID, days: int = 30, db: Session = Depends(get_db)):
    from datetime import datetime, timezone, timedelta
    since = datetime.now(timezone.utc) - timedelta(days=days)
    return (db.query(PriceHistory)
            .filter(PriceHistory.product_id == product_id,
                    PriceHistory.scraped_at >= since)
            .order_by(PriceHistory.scraped_at.asc())
            .all())
```

- [ ] **Step 5: Register router in `main.py`**

```python
from routes.products import router as products_router
app.include_router(products_router)
```

- [ ] **Step 6: Run tests — expect PASS**

```bash
pytest tests/test_routes/test_products.py -v
```

- [ ] **Step 7: Commit**

```bash
git add services/api/routes/products.py services/api/schemas/product.py services/api/main.py tests/test_routes/
git commit -m "feat: products + price history API routes"
```

---

### Task 14: Watchlist, Coupons, Stats API routes

**Files:**
- Create: `services/api/routes/watchlist.py`
- Create: `services/api/routes/coupons.py`
- Create: `services/api/routes/stats.py`
- Create: `services/api/schemas/watchlist.py`
- Create: `services/api/schemas/coupon.py`
- Create: `services/api/schemas/stats.py`

- [ ] **Step 1: Write tests for watchlist CRUD**

```python
# tests/test_routes/test_watchlist.py
def test_add_to_watchlist(client, db):
    store = make_store(db)
    product = make_product(db, store.id)
    resp = client.post("/watchlist", json={
        "product_id": str(product.id),
        "target_price": 80.0,
        "alert_on_drop_pct": 15.0,
        "alert_on_historic_low": True
    })
    assert resp.status_code == 201

def test_get_watchlist(client, db):
    resp = client.get("/watchlist")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)

def test_delete_from_watchlist(client, db):
    store = make_store(db)
    product = make_product(db, store.id)
    create_resp = client.post("/watchlist", json={"product_id": str(product.id)})
    item_id = create_resp.json()["id"]
    del_resp = client.delete(f"/watchlist/{item_id}")
    assert del_resp.status_code == 204
```

- [ ] **Step 2: Create `services/api/schemas/watchlist.py`**

```python
from pydantic import BaseModel
from typing import Optional
from uuid import UUID

class WatchlistIn(BaseModel):
    product_id: UUID
    target_price: Optional[float] = None
    alert_on_drop_pct: Optional[float] = None
    alert_on_historic_low: bool = True
```

- [ ] **Step 3: Implement `routes/watchlist.py`**

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from database import get_db
from models.watchlist import Watchlist
from schemas.watchlist import WatchlistIn

router = APIRouter(prefix="/watchlist", tags=["watchlist"])

@router.get("")
def list_watchlist(db: Session = Depends(get_db)):
    return db.query(Watchlist).filter(Watchlist.active == True).all()

@router.post("", status_code=status.HTTP_201_CREATED)
def add_to_watchlist(body: WatchlistIn, db: Session = Depends(get_db)):
    item = Watchlist(**body.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_watchlist(item_id: UUID, db: Session = Depends(get_db)):
    item = db.query(Watchlist).filter(Watchlist.id == item_id).first()
    if not item:
        raise HTTPException(404)
    item.active = False
    db.commit()
```

- [ ] **Step 3: Implement `routes/stats.py`** (dashboard home data)

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone, timedelta
from database import get_db
from models.product import Product
from models.watchlist import Watchlist
from models.coupon import Coupon
from models.price_history import PriceHistory

router = APIRouter(prefix="/stats", tags=["stats"])

@router.get("")
def get_stats(db: Session = Depends(get_db)):
    total_products = db.query(func.count(Product.id)).scalar()
    watchlist_count = db.query(func.count(Watchlist.id)).filter(Watchlist.active == True).scalar()
    active_coupons = db.query(func.count(Coupon.id)).filter(
        (Coupon.expires_at == None) | (Coupon.expires_at > datetime.now(timezone.utc))
    ).scalar()
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    # Products that had a price drop in last 24h
    drops_today = (db.query(func.count(func.distinct(PriceHistory.product_id)))
                   .filter(PriceHistory.scraped_at >= since)
                   .scalar())
    return {
        "total_products": total_products,
        "watchlist_count": watchlist_count,
        "active_coupons": active_coupons,
        "drops_today": drops_today,
    }
```

- [ ] **Step 4: Create `services/api/routes/alerts.py`**

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models.alert_log import AlertLog

router = APIRouter(prefix="/alerts", tags=["alerts"])

@router.get("")
def list_alerts(limit: int = 50, db: Session = Depends(get_db)):
    return (db.query(AlertLog)
            .order_by(AlertLog.sent_at.desc())
            .limit(limit)
            .all())
```

- [ ] **Step 5: Register all routers in `main.py`**

```python
from routes.products import router as products_router
from routes.watchlist import router as watchlist_router
from routes.coupons import router as coupons_router
from routes.stats import router as stats_router
from routes.alerts import router as alerts_router

app.include_router(products_router)
app.include_router(watchlist_router)
app.include_router(coupons_router)
app.include_router(stats_router)
app.include_router(alerts_router)
```

- [ ] **Step 6: Run all route tests and commit**

```bash
pytest tests/test_routes/ -v
git add services/api/routes/ services/api/schemas/ services/api/main.py tests/test_routes/
git commit -m "feat: watchlist, coupons, stats, alerts API routes"
```

---

## Phase 5: Alert Engine + Telegram Bot

### Task 15: Alert engine (price drop + historic low detection)

**Files:**
- Create: `services/api/alert_engine.py`
- Create: `tests/test_alert_engine.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_alert_engine.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/api"))
from unittest.mock import MagicMock, patch
from alert_engine import check_price_alerts, AlertEvent

def make_watchlist_item(target_price=None, drop_pct=None, historic_low=True):
    item = MagicMock()
    item.target_price = target_price
    item.alert_on_drop_pct = drop_pct
    item.alert_on_historic_low = historic_low
    item.active = True
    return item

def make_product(current_price=80.0, previous_price=100.0, historic_low=80.0):
    p = MagicMock()
    p.id = "test-id"
    p.name = "Nike Air Max"
    p.current_price = current_price
    p.url = "https://nike.com/x"
    return p

def test_target_price_triggers_alert():
    item = make_watchlist_item(target_price=85.0)
    product = make_product(current_price=80.0)
    events = check_price_alerts(product, previous_price=100.0, watchlist=item,
                                 all_time_low=90.0)
    assert any(e.type == "price_drop" for e in events)

def test_drop_pct_triggers_alert():
    item = make_watchlist_item(drop_pct=15.0)
    product = make_product(current_price=80.0)
    events = check_price_alerts(product, previous_price=100.0, watchlist=item,
                                 all_time_low=90.0)
    assert any(e.type == "price_drop" for e in events)

def test_no_alert_when_price_unchanged():
    item = make_watchlist_item(drop_pct=15.0)
    product = make_product(current_price=100.0)
    events = check_price_alerts(product, previous_price=100.0, watchlist=item,
                                 all_time_low=90.0)
    assert len(events) == 0

def test_historic_low_triggers_alert():
    item = make_watchlist_item(historic_low=True)
    product = make_product(current_price=75.0)
    events = check_price_alerts(product, previous_price=100.0, watchlist=item,
                                 all_time_low=80.0)
    assert any(e.type == "historic_low" for e in events)
```

- [ ] **Step 2: Run — expect FAIL**

```bash
pytest tests/test_alert_engine.py -v
```

- [ ] **Step 3: Implement `services/api/alert_engine.py`**

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class AlertEvent:
    type: str  # 'price_drop', 'historic_low'
    product_id: str
    product_name: str
    product_url: str
    current_price: float
    previous_price: Optional[float] = None
    drop_pct: Optional[float] = None

def check_price_alerts(product, previous_price: float, watchlist,
                        all_time_low: float) -> list[AlertEvent]:
    events = []
    current = float(product.current_price)
    if current >= previous_price:
        return events  # price didn't drop

    drop_pct = (1 - current / previous_price) * 100 if previous_price > 0 else 0

    # Target price condition
    if watchlist.target_price and current <= float(watchlist.target_price):
        events.append(AlertEvent(
            type="price_drop", product_id=str(product.id),
            product_name=product.name, product_url=product.url,
            current_price=current, previous_price=previous_price, drop_pct=drop_pct,
        ))

    # Percent drop condition
    if watchlist.alert_on_drop_pct and drop_pct >= float(watchlist.alert_on_drop_pct):
        if not any(e.type == "price_drop" for e in events):
            events.append(AlertEvent(
                type="price_drop", product_id=str(product.id),
                product_name=product.name, product_url=product.url,
                current_price=current, previous_price=previous_price, drop_pct=drop_pct,
            ))

    # Historic low condition
    if watchlist.alert_on_historic_low and current < all_time_low:
        events.append(AlertEvent(
            type="historic_low", product_id=str(product.id),
            product_name=product.name, product_url=product.url,
            current_price=current, previous_price=previous_price, drop_pct=drop_pct,
        ))

    return events
```

- [ ] **Step 4: Run — expect PASS**

```bash
pytest tests/test_alert_engine.py -v
```

- [ ] **Step 5: Commit**

```bash
git add services/api/alert_engine.py tests/test_alert_engine.py
git commit -m "feat: alert engine — price drop and historic low detection"
```

---

### Task 16: Telegram bot

**Files:**
- Create: `services/api/telegram_bot.py`

- [ ] **Step 1: Write test**

```python
# tests/test_telegram_bot.py
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/api"))
from unittest.mock import patch, AsyncMock
from alert_engine import AlertEvent

def test_format_price_drop_message():
    from telegram_bot import format_alert_message
    event = AlertEvent(type="price_drop", product_id="x",
                       product_name="Nike Air Max 270", product_url="https://nike.com/x",
                       current_price=89.0, previous_price=120.0, drop_pct=27.5)
    msg = format_alert_message(event)
    assert "Nike Air Max 270" in msg
    assert "$89" in msg
    assert "27.5%" in msg

def test_format_historic_low_message():
    from telegram_bot import format_alert_message
    event = AlertEvent(type="historic_low", product_id="x",
                       product_name="Lululemon Short", product_url="https://lululemon.com/x",
                       current_price=49.0, previous_price=68.0, drop_pct=27.9)
    msg = format_alert_message(event)
    assert "mínimo histórico" in msg.lower() or "historic" in msg.lower()
```

- [ ] **Step 2: Implement `services/api/telegram_bot.py`**

```python
import os
import asyncio
import telegram
from alert_engine import AlertEvent
from models.coupon import Coupon

_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

def format_alert_message(event: AlertEvent) -> str:
    if event.type == "historic_low":
        return (
            f"🏆 Mínimo histórico detectado!\n"
            f"*{event.product_name}*\n"
            f"💰 Precio: *${event.current_price:.2f}*"
            + (f" (antes ${event.previous_price:.2f}, -{event.drop_pct:.1f}%)" if event.previous_price else "")
            + f"\n🔗 {event.product_url}"
        )
    return (
        f"📉 Bajada de precio!\n"
        f"*{event.product_name}*\n"
        f"💰 Antes: ${event.previous_price:.2f} → Ahora: *${event.current_price:.2f}*"
        + (f" (-{event.drop_pct:.1f}%)" if event.drop_pct else "")
        + f"\n🔗 {event.product_url}"
    )

def format_coupon_message(coupon: Coupon, store_name: str) -> str:
    expiry = coupon.expires_at.strftime("hasta %d %b") if coupon.expires_at else "sin expiración"
    discount = (f"{coupon.discount_value:.0f}% off" if coupon.discount_type == "percent"
                else f"${coupon.discount_value:.0f} off")
    return (
        f"🏷️ Nuevo cupón de *{store_name}*\n"
        f"Código: `{coupon.code}`\n"
        f"{discount} · {expiry}"
        + (f" · mínimo ${coupon.min_order:.0f}" if coupon.min_order else "")
    )

async def send_message_async(text: str) -> None:
    if not (_BOT_TOKEN and _CHAT_ID):
        print(f"[Telegram disabled] {text}")
        return
    bot = telegram.Bot(token=_BOT_TOKEN)
    await bot.send_message(chat_id=_CHAT_ID, text=text, parse_mode="Markdown")

def send_message(text: str) -> None:
    # Always create a new event loop — safe to call from APScheduler ThreadPoolExecutor
    # threads (which have no running loop). Do NOT use asyncio.run() from an async context.
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(send_message_async(text))
    finally:
        loop.close()
```

- [ ] **Step 3: Run tests + commit**

```bash
pytest tests/test_telegram_bot.py -v
git add services/api/telegram_bot.py tests/test_telegram_bot.py
git commit -m "feat: Telegram bot — price drop and coupon alert messages"
```

---

## Phase 6: APScheduler Jobs

### Task 17: Scheduler setup + scraping jobs + data retention

**Files:**
- Create: `services/api/scheduler.py`
- Modify: `services/api/main.py`

- [ ] **Step 1: Implement `services/api/scheduler.py`**

```python
import importlib
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ThreadPoolExecutor as APSThreadPool
from sqlalchemy.orm import Session
from database import SessionLocal
from models.store import Store
from models.watchlist import Watchlist
from models.product import Product
from models.price_history import PriceHistory
from repository import upsert_product, record_price_if_changed
from alert_engine import check_price_alerts
from telegram_bot import send_message, format_alert_message

logger = logging.getLogger(__name__)

executors = {"default": APSThreadPool(max_workers=3)}
scheduler = BackgroundScheduler(executors=executors)

_SCRAPER_CLASS_NAMES = {
    "scrapers.nike": "NikeScraper",
    "scrapers.adidas": "AdidasScraper",
    "scrapers.alo_yoga": "AloYogaScraper",
    "scrapers.lululemon": "LululemonScraper",
    "scrapers.on_cloud": "OnCloudScraper",
    "scrapers.new_balance": "NewBalanceScraper",
    "scrapers.under_armour": "UnderArmourScraper",
    "scrapers.retailmenot": "RetailMeNotScraper",
}

def _get_scraper(module_path: str):
    class_name = _SCRAPER_CLASS_NAMES.get(module_path)
    if not class_name:
        raise ValueError(f"No scraper class registered for module '{module_path}'. Add it to _SCRAPER_CLASS_NAMES.")
    mod = importlib.import_module(module_path)
    return getattr(mod, class_name)()

def run_category_scrape(store_id: str, scraper_module: str, category_urls: list[str]):
    db: Session = SessionLocal()
    try:
        scraper = _get_scraper(scraper_module)
        for url in category_urls:
            products = scraper.scrape_category(url)
            for scraped in products:
                product = upsert_product(db, store_id=store_id, scraped=scraped)
                record_price_if_changed(db, product, scraped)
    except Exception as e:
        logger.error(f"Category scrape failed for {scraper_module}: {e}")
    finally:
        db.close()

def run_watchlist_scrape():
    db: Session = SessionLocal()
    try:
        items = db.query(Watchlist).filter(Watchlist.active == True).all()
        for item in items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if not product:
                continue
            store = product.store
            scraper = _get_scraper(store.scraper_module)
            scraped = scraper.scrape_product(product.url)
            if not scraped:
                continue
            previous_price = float(product.current_price) if product.current_price else None
            changed = record_price_if_changed(db, product, scraped)
            if changed and previous_price:
                all_time_low = db.query(PriceHistory.price).filter_by(
                    product_id=product.id).order_by(PriceHistory.price.asc()).first()
                low_val = float(all_time_low[0]) if all_time_low else scraped.current_price
                events = check_price_alerts(
                    product, previous_price=previous_price,
                    watchlist=item, all_time_low=low_val
                )
                for event in events:
                    send_message(format_alert_message(event))
    except Exception as e:
        logger.error(f"Watchlist scrape failed: {e}")
    finally:
        db.close()

def run_data_retention():
    db: Session = SessionLocal()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(days=90)
        deleted = db.query(PriceHistory).filter(PriceHistory.scraped_at < cutoff).delete()
        db.commit()
        logger.info(f"Data retention: deleted {deleted} price_history rows older than 90 days")
    finally:
        db.close()

def start_scheduler(db: Session):
    stores = db.query(Store).filter(Store.active == True).all()
    for store in stores:
        # Category scrape at store-defined interval
        scheduler.add_job(
            run_category_scrape,
            "interval",
            minutes=store.scrape_interval_min,
            args=[str(store.id), store.scraper_module, []],  # URLs populated by seed
            id=f"category_{store.id}",
            replace_existing=True,
        )
    # Watchlist: every 60 minutes regardless of store interval
    scheduler.add_job(run_watchlist_scrape, "interval", minutes=60,
                      id="watchlist_scrape", replace_existing=True)
    # Data retention: daily at 3 AM
    scheduler.add_job(run_data_retention, "cron", hour=3,
                      id="data_retention", replace_existing=True)
    scheduler.start()
    logger.info("Scheduler started")
```

- [ ] **Step 2: Wire scheduler into `main.py` lifespan**

```python
# services/api/main.py
from fastapi import FastAPI
from contextlib import asynccontextmanager
from database import SessionLocal
from scheduler import start_scheduler, scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        start_scheduler(db)
    finally:
        db.close()
    yield
    scheduler.shutdown()

app = FastAPI(title="PriceIntel API", lifespan=lifespan)
# ... routers
```

- [ ] **Step 3: Commit**

```bash
git add services/api/scheduler.py services/api/main.py
git commit -m "feat: APScheduler — category scrape, watchlist scrape (1h), data retention (3AM)"
```

---

## Phase 7: Seed Data + Nginx + Next.js Dashboard

### Task 18: Seed stores script

**Files:**
- Create: `scripts/seed_stores.py`

- [ ] **Step 1: Create `scripts/seed_stores.py`**

```python
"""
Run: docker compose exec api python -m scripts.seed_stores
Inserts the initial store configurations into the database.
"""
import sys, os
sys.path.insert(0, "/app")

from database import SessionLocal
from models.store import Store

STORES = [
    {"name": "Nike", "base_url": "https://www.nike.com", "scraper_module": "scrapers.nike",
     "use_proxy": True, "scrape_interval_min": 240},
    {"name": "Adidas", "base_url": "https://www.adidas.com", "scraper_module": "scrapers.adidas",
     "use_proxy": True, "scrape_interval_min": 240},
    {"name": "Alo Yoga", "base_url": "https://www.aloyoga.com", "scraper_module": "scrapers.alo_yoga",
     "use_proxy": False, "scrape_interval_min": 240},
    {"name": "Lululemon", "base_url": "https://www.lululemon.com", "scraper_module": "scrapers.lululemon",
     "use_proxy": True, "scrape_interval_min": 240},
    {"name": "On Cloud", "base_url": "https://www.on-running.com", "scraper_module": "scrapers.on_cloud",
     "use_proxy": False, "scrape_interval_min": 240},
    {"name": "New Balance", "base_url": "https://www.newbalance.com", "scraper_module": "scrapers.new_balance",
     "use_proxy": False, "scrape_interval_min": 240},
    {"name": "Under Armour", "base_url": "https://www.underarmour.com", "scraper_module": "scrapers.under_armour",
     "use_proxy": False, "scrape_interval_min": 240},
    {"name": "RetailMeNot", "base_url": "https://www.retailmenot.com", "scraper_module": "scrapers.retailmenot",
     "use_proxy": False, "scrape_interval_min": 360},
]

def seed():
    db = SessionLocal()
    try:
        for s in STORES:
            existing = db.query(Store).filter_by(scraper_module=s["scraper_module"]).first()
            if not existing:
                db.add(Store(**s))
                print(f"Added: {s['name']}")
            else:
                print(f"Skipped (exists): {s['name']}")
        db.commit()
        print("Done.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
```

- [ ] **Step 2: Commit**

```bash
git add scripts/seed_stores.py
git commit -m "feat: seed_stores script — inserts all 8 initial store configurations"
```

---

### Task 19: Nginx configuration

**Files:**
- Create: `infra/nginx.conf`

- [ ] **Step 1: Create `infra/nginx.conf`**

```nginx
server {
    listen 80;

    # HTTP Basic Auth — credentials set in .env and pre-hashed via htpasswd
    auth_basic "PriceIntel";
    auth_basic_user_file /etc/nginx/.htpasswd;

    location /api/ {
        proxy_pass http://api:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location / {
        proxy_pass http://dashboard:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

> **Note:** Generate `.htpasswd` on the VPS:
> ```bash
> docker compose exec nginx sh -c "apk add apache2-utils && htpasswd -cb /etc/nginx/.htpasswd $DASHBOARD_AUTH_USER $DASHBOARD_AUTH_PASS"
> ```

- [ ] **Step 2: Commit**

```bash
git add infra/nginx.conf
git commit -m "feat: nginx config — HTTP Basic Auth + API/dashboard routing"
```

---

### Task 20: Next.js dashboard setup + API client

**Files:**
- Create: `services/dashboard/package.json`
- Create: `services/dashboard/lib/api.ts`
- Create: `services/dashboard/app/layout.tsx`

- [ ] **Step 1: Initialize Next.js project**

```bash
cd services/dashboard
npx create-next-app@latest . --typescript --tailwind --app --no-src-dir --no-git
```

- [ ] **Step 2: Install Recharts**

```bash
npm install recharts
```

- [ ] **Step 3: Create `services/dashboard/lib/api.ts`**

```typescript
const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface Product {
  id: string;
  store_id: string;
  name: string;
  url: string;
  sku: string;
  category: string | null;
  image_url: string | null;
  current_price: number | null;
  original_price: number | null;
  currency: string;
  in_stock: boolean;
  last_scraped_at: string | null;
}

export interface PriceHistory {
  id: string;
  product_id: string;
  price: number;
  original_price: number | null;
  discount_pct: number | null;
  in_stock: boolean;
  scraped_at: string;
}

export interface Stats {
  total_products: number;
  watchlist_count: number;
  active_coupons: number;
  drops_today: number;
}

export interface Coupon {
  id: string;
  store_id: string;
  code: string;
  description: string | null;
  discount_type: "percent" | "fixed";
  discount_value: number;
  expires_at: string | null;
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) throw new Error(`API ${path} → ${res.status}`);
  return res.json();
}

export const api = {
  getStats: () => apiFetch<Stats>("/stats"),
  getProducts: (storeId?: string) =>
    apiFetch<Product[]>(`/products${storeId ? `?store_id=${storeId}` : ""}`),
  getProduct: (id: string) => apiFetch<Product>(`/products/${id}`),
  getPriceHistory: (id: string, days = 30) =>
    apiFetch<PriceHistory[]>(`/products/${id}/history?days=${days}`),
  getWatchlist: () => apiFetch<any[]>("/watchlist"),
  addToWatchlist: (body: object) =>
    apiFetch("/watchlist", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(body) }),
  removeFromWatchlist: (id: string) =>
    apiFetch(`/watchlist/${id}`, { method: "DELETE" }),
  getCoupons: () => apiFetch<Coupon[]>("/coupons"),
  getAlerts: () => apiFetch<any[]>("/alerts"),
};
```

- [ ] **Step 4: Create `services/dashboard/app/layout.tsx`**

```tsx
import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Link from "next/link";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = { title: "PriceIntel" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body className={`${inter.className} bg-gray-950 text-gray-100 min-h-screen`}>
        <nav className="border-b border-gray-800 px-6 py-3 flex items-center gap-6">
          <span className="text-purple-400 font-bold text-lg">⚡ PriceIntel</span>
          {[
            { href: "/", label: "Dashboard" },
            { href: "/watchlist", label: "Watchlist" },
            { href: "/products", label: "Productos" },
            { href: "/coupons", label: "Cupones" },
            { href: "/alerts", label: "Alertas" },
          ].map(({ href, label }) => (
            <Link key={href} href={href} className="text-gray-400 hover:text-white text-sm transition-colors">
              {label}
            </Link>
          ))}
        </nav>
        <main className="p-6">{children}</main>
      </body>
    </html>
  );
}
```

- [ ] **Step 5: Commit**

```bash
git add services/dashboard/
git commit -m "feat: Next.js dashboard setup — layout, nav, typed API client"
```

---

### Task 21: Dashboard pages

**Files:**
- Create: `services/dashboard/app/page.tsx` (home)
- Create: `services/dashboard/components/StatsBar.tsx`
- Create: `services/dashboard/components/ProductCard.tsx`
- Create: `services/dashboard/components/PriceHistoryChart.tsx`
- Create: `services/dashboard/app/watchlist/page.tsx`
- Create: `services/dashboard/components/WatchlistForm.tsx`
- Create: `services/dashboard/app/products/page.tsx`
- Create: `services/dashboard/app/products/[id]/page.tsx`
- Create: `services/dashboard/app/coupons/page.tsx`
- Create: `services/dashboard/components/CouponCard.tsx`
- Create: `services/dashboard/app/alerts/page.tsx`

- [ ] **Step 1: Create `components/StatsBar.tsx`**

```tsx
import { Stats } from "@/lib/api";

export function StatsBar({ stats }: { stats: Stats }) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
      {[
        { label: "Productos", value: stats.total_products, color: "text-purple-400" },
        { label: "En Watchlist", value: stats.watchlist_count, color: "text-yellow-400" },
        { label: "Bajaron Hoy", value: stats.drops_today, color: "text-green-400" },
        { label: "Cupones Activos", value: stats.active_coupons, color: "text-red-400" },
      ].map(({ label, value, color }) => (
        <div key={label} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
          <div className="text-xs text-gray-500 uppercase mb-1">{label}</div>
          <div className={`text-2xl font-bold ${color}`}>{value}</div>
        </div>
      ))}
    </div>
  );
}
```

- [ ] **Step 2: Create `components/ProductCard.tsx`**

```tsx
import { Product } from "@/lib/api";
import Link from "next/link";

export function ProductCard({ product }: { product: Product }) {
  const discount = product.original_price && product.current_price
    ? Math.round((1 - product.current_price / product.original_price) * 100)
    : null;

  return (
    <Link href={`/products/${product.id}`}>
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-4 hover:border-purple-500 transition-colors cursor-pointer">
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1">
            <div className="font-semibold text-sm">{product.name}</div>
            <div className="text-xs text-gray-500 mt-1">{product.sku}</div>
          </div>
          <div className="text-right flex-shrink-0">
            <div className="text-green-400 font-bold">${product.current_price?.toFixed(2)}</div>
            {product.original_price && (
              <div className="text-xs text-gray-500 line-through">${product.original_price.toFixed(2)}</div>
            )}
          </div>
        </div>
        {discount && discount > 0 && (
          <div className="mt-2">
            <span className="bg-green-900 text-green-400 text-xs rounded px-2 py-0.5 font-bold">
              -{discount}%
            </span>
          </div>
        )}
      </div>
    </Link>
  );
}
```

- [ ] **Step 3: Create `components/PriceHistoryChart.tsx`**

```tsx
"use client";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { PriceHistory } from "@/lib/api";

export function PriceHistoryChart({ history }: { history: PriceHistory[] }) {
  const data = history.map(h => ({
    date: new Date(h.scraped_at).toLocaleDateString("es", { month: "short", day: "numeric" }),
    price: h.price,
  }));

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
      <div className="text-sm text-gray-400 mb-3">Historial de Precio</div>
      <ResponsiveContainer width="100%" height={200}>
        <LineChart data={data}>
          <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#6b7280" }} />
          <YAxis tick={{ fontSize: 11, fill: "#6b7280" }} domain={["auto", "auto"]} />
          <Tooltip
            contentStyle={{ backgroundColor: "#111827", border: "1px solid #374151", borderRadius: 8 }}
            labelStyle={{ color: "#9ca3af" }}
            formatter={(v: number) => [`$${v.toFixed(2)}`, "Precio"]}
          />
          <Line type="monotone" dataKey="price" stroke="#a855f7" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
```

- [ ] **Step 4: Create `app/page.tsx` (home)**

```tsx
import { api } from "@/lib/api";
import { StatsBar } from "@/components/StatsBar";
import { ProductCard } from "@/components/ProductCard";

export const revalidate = 60;

export default async function HomePage() {
  const [stats, products] = await Promise.all([api.getStats(), api.getProducts()]);
  const recent = products
    .filter(p => p.current_price && p.original_price && p.current_price < p.original_price)
    .sort((a, b) => {
      const da = 1 - (a.current_price! / a.original_price!);
      const db2 = 1 - (b.current_price! / b.original_price!);
      return db2 - da;
    })
    .slice(0, 20);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Dashboard</h1>
      <StatsBar stats={stats} />
      <h2 className="text-lg font-semibold mb-4 text-gray-300">Mejores Descuentos</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {recent.map(p => <ProductCard key={p.id} product={p} />)}
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Create remaining pages**

`app/products/[id]/page.tsx` — fetch product + history, render `PriceHistoryChart` + product details + "Add to watchlist" button.

`app/watchlist/page.tsx` — list watchlist items with product info + remove button.

`app/coupons/page.tsx` — render `CouponCard` list sorted by discount_value DESC.

`app/alerts/page.tsx` — table of alerts_log sorted by sent_at DESC.

`components/CouponCard.tsx` — needs `"use client"` for the `onClick` clipboard handler:
```tsx
"use client";
import { Coupon } from "@/lib/api";

export function CouponCard({ coupon, storeName }: { coupon: Coupon; storeName: string }) {
  return (
    <div className="bg-gray-900 border border-red-900 rounded-xl p-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-red-400 font-bold font-mono text-lg">{coupon.code}</div>
          <div className="text-sm text-gray-400 mt-1">{storeName} · {coupon.description}</div>
        </div>
        <button
          onClick={() => navigator.clipboard.writeText(coupon.code)}
          className="text-xs bg-red-900 text-red-300 px-3 py-1 rounded hover:bg-red-800"
        >
          Copiar
        </button>
      </div>
      {coupon.expires_at && (
        <div className="text-xs text-gray-600 mt-2">
          Expira: {new Date(coupon.expires_at).toLocaleDateString("es")}
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 6: Test dashboard locally**

```bash
cd services/dashboard
npm run dev
# Open http://localhost:3000 and verify navigation, data loads from API
```

- [ ] **Step 7: Commit**

```bash
git add services/dashboard/
git commit -m "feat: Next.js dashboard — all pages and components"
```

---

## Phase 8: End-to-End Smoke Test + Deploy

### Task 22: Full stack smoke test

- [ ] **Step 1: Start all services**

```bash
docker compose up -d --build
```

- [ ] **Step 2: Verify health**

```bash
curl http://localhost:8000/health
# Expected: {"status":"ok"}
```

- [ ] **Step 3: Seed stores**

```bash
docker compose exec api python -m scripts.seed_stores
# Expected: "Added: Nike", "Added: Adidas", ... x8
```

- [ ] **Step 4: Verify stores seeded**

```bash
curl http://localhost:8000/stats
# Expected: {"total_products":0,"watchlist_count":0,"active_coupons":0,"drops_today":0}
```

- [ ] **Step 5: Trigger manual scrape of Alo Yoga (simplest scraper)**

```bash
docker compose exec api python -c "
from scrapers.alo_yoga import AloYogaScraper
s = AloYogaScraper()
products = s.scrape_category('https://www.aloyoga.com/collections/sale')
print(f'Found {len(products)} products')
for p in products[:3]:
    print(p.name, p.current_price)
"
```
Expected: list of products with prices.

- [ ] **Step 6: Verify dashboard renders at http://localhost:80**

Open browser → verify nav, stats cards, product list loads.

- [ ] **Step 7: Set up Telegram bot**

1. Create a bot via `@BotFather` → get `TELEGRAM_BOT_TOKEN`
2. Get your `TELEGRAM_CHAT_ID`: send a message to the bot, then call `https://api.telegram.org/bot<TOKEN>/getUpdates`
3. Fill both in `.env`
4. Test alert manually:

```bash
docker compose exec api python -c "
from telegram_bot import send_message
send_message('✅ PriceIntel conectado correctamente!')
"
```
Expected: message arrives in Telegram.

- [ ] **Step 8: Final commit**

```bash
git add .
git commit -m "feat: complete PriceIntel system — end-to-end smoke test passing"
```

---

## VPS Deploy Checklist

After local validation:

- [ ] Provision Hetzner CX22 (`2 vCPU, 4GB RAM, ~$4/mo`)
- [ ] SSH in, install Docker: `curl -fsSL https://get.docker.com | sh`
- [ ] `git clone` the repo onto the VPS
- [ ] Copy `.env` with production values
- [ ] `docker compose up -d --build`
- [ ] `docker compose exec api python -m scripts.seed_stores`
- [ ] Generate htpasswd: `docker compose exec nginx sh -c "apk add apache2-utils && htpasswd -cb /etc/nginx/.htpasswd $DASHBOARD_AUTH_USER $DASHBOARD_AUTH_PASS"`
- [ ] (Optional) Point a domain to the VPS IP and set up Certbot for TLS
- [ ] Verify Telegram alert arrives
- [ ] Monitor logs for first 24h: `docker compose logs -f api`

---

## Test Coverage Summary

| Area | Test File | Key Tests |
|------|-----------|-----------|
| Base scraper | `test_scrapers/test_base.py` | ScrapedProduct fields, BaseScraper defaults |
| Anti-bot utils | `test_scrapers/test_utils.py` | UA rotation, retry logic, backoff |
| Alo Yoga scraper | `test_scrapers/test_alo_yoga.py` | Mocked HTML → correct product extraction |
| Repository | `test_repository.py` | UPSERT behavior, price change detection |
| Alert engine | `test_alert_engine.py` | target_price, drop_pct, historic_low conditions |
| Telegram bot | `test_telegram_bot.py` | Message format correctness |
| Products API | `test_routes/test_products.py` | CRUD + 404 handling |
| Watchlist API | `test_routes/test_watchlist.py` | Add/list/remove |
| Stats API | `test_routes/test_stats.py` | Correct aggregation |
