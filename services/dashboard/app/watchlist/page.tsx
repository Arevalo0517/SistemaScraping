"use client";
import { useEffect, useState } from "react";
import { api, WatchlistItem, Product } from "@/lib/api";
import Link from "next/link";

export default function WatchlistPage() {
  const [items, setItems] = useState<WatchlistItem[]>([]);
  const [products, setProducts] = useState<Record<string, Product>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.getWatchlist(), api.getProducts()])
      .then(([wl, prods]) => {
        setItems(wl);
        setProducts(Object.fromEntries(prods.map((p) => [p.id, p])));
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const remove = async (id: string) => {
    try {
      await api.removeFromWatchlist(id);
      setItems((prev) => prev.filter((i) => i.id !== id));
    } catch {}
  };

  if (loading) return <p className="text-gray-500 text-sm">Cargando...</p>;

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Watchlist ({items.length})</h1>
      {items.length === 0 ? (
        <p className="text-gray-500 text-sm">
          Watchlist vacía. Agrega productos desde{" "}
          <Link href="/products" className="text-purple-400 hover:underline">
            Productos
          </Link>.
        </p>
      ) : (
        <div className="flex flex-col gap-4">
          {items.map((item) => {
            const product = products[item.product_id];
            return (
              <div
                key={item.id}
                className="bg-gray-900 border border-gray-800 rounded-xl p-4 flex items-center gap-4"
              >
                <div className="flex-1 min-w-0">
                  <div className="font-medium truncate">
                    {product?.name ?? item.product_id}
                  </div>
                  <div className="text-sm text-gray-500 mt-1 flex flex-wrap gap-x-3">
                    {product && (
                      <span className="text-green-400">
                        ${product.current_price?.toFixed(2)}
                      </span>
                    )}
                    {item.target_price && <span>Objetivo: ${item.target_price}</span>}
                    {item.alert_on_drop_pct && <span>Bajada: {item.alert_on_drop_pct}%</span>}
                    {item.alert_on_historic_low && <span>Mínimo histórico ✓</span>}
                  </div>
                </div>
                <button
                  onClick={() => remove(item.id)}
                  className="text-xs text-red-400 hover:text-red-300 border border-red-900/50 px-3 py-1.5 rounded-lg flex-shrink-0"
                >
                  Quitar
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
