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
