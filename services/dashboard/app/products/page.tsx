import { api } from "@/lib/api";
import { ProductCard } from "@/components/ProductCard";

export const dynamic = "force-dynamic";

export default async function ProductsPage() {
  let products: Awaited<ReturnType<typeof api.getProducts>> = [];
  try { products = await api.getProducts(); } catch {}

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Productos ({products.length})</h1>
      {products.length === 0 ? (
        <p className="text-gray-500 text-sm">
          Sin productos todavía. Los scrapers los llenarán automáticamente.
        </p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {products.map((p) => <ProductCard key={p.id} product={p} />)}
        </div>
      )}
    </div>
  );
}
