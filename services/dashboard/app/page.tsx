import { api } from "@/lib/api";
import { StatsBar } from "@/components/StatsBar";
import { ProductCard } from "@/components/ProductCard";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  let stats = { total_products: 0, watchlist_count: 0, active_coupons: 0, drops_today: 0 };
  let products: Awaited<ReturnType<typeof api.getProducts>> = [];

  try {
    [stats, products] = await Promise.all([api.getStats(), api.getProducts()]);
  } catch {
    // API not yet available — show empty state
  }

  const withDiscount = products
    .filter((p) => p.current_price && p.original_price && p.current_price < p.original_price)
    .sort((a, b) => {
      const da = 1 - (a.current_price! / a.original_price!);
      const db = 1 - (b.current_price! / b.original_price!);
      return db - da;
    })
    .slice(0, 20);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Dashboard</h1>
      <StatsBar stats={stats} />
      <h2 className="text-lg font-semibold mb-4 text-gray-300">Mejores Descuentos</h2>
      {withDiscount.length === 0 ? (
        <p className="text-gray-500 text-sm">
          Sin productos con descuento todavía. Los scrapers llenarán esto automáticamente.
        </p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {withDiscount.map((p) => (
            <ProductCard key={p.id} product={p} />
          ))}
        </div>
      )}
    </div>
  );
}
