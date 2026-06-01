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

export interface WatchlistItem {
  id: string;
  product_id: string;
  target_price: number | null;
  alert_on_drop_pct: number | null;
  alert_on_historic_low: boolean;
  active: boolean;
  created_at: string;
}

export interface Coupon {
  id: string;
  store_id: string;
  code: string;
  description: string | null;
  discount_type: "percent" | "fixed";
  discount_value: number;
  expires_at: string | null;
  verified: boolean;
  found_at: string;
}

export interface Alert {
  id: string;
  type: string;
  product_id: string | null;
  message: string;
  sent_via: string;
  sent_at: string | null;
}

export interface Stats {
  total_products: number;
  watchlist_count: number;
  active_coupons: number;
  drops_today: number;
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store", ...init });
  if (!res.ok) throw new Error(`API ${path} → ${res.status}`);
  return res.json();
}

export const api = {
  getStats: () => apiFetch<Stats>("/stats"),
  getProducts: (params?: { store_id?: string; in_stock?: boolean }) => {
    const qs = new URLSearchParams();
    if (params?.store_id) qs.set("store_id", params.store_id);
    if (params?.in_stock !== undefined) qs.set("in_stock", String(params.in_stock));
    return apiFetch<Product[]>(`/products${qs.toString() ? "?" + qs : ""}`);
  },
  getProduct: (id: string) => apiFetch<Product>(`/products/${id}`),
  getPriceHistory: (id: string, days = 30) =>
    apiFetch<PriceHistory[]>(`/products/${id}/history?days=${days}`),
  getWatchlist: () => apiFetch<WatchlistItem[]>("/watchlist"),
  addToWatchlist: (body: {
    product_id: string;
    target_price?: number;
    alert_on_drop_pct?: number;
    alert_on_historic_low?: boolean;
  }) =>
    apiFetch<WatchlistItem>("/watchlist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  removeFromWatchlist: (id: string) =>
    apiFetch(`/watchlist/${id}`, { method: "DELETE" }),
  getCoupons: () => apiFetch<Coupon[]>("/coupons"),
  getAlerts: () => apiFetch<Alert[]>("/alerts"),
};
