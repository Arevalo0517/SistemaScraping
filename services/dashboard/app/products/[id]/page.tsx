import { api } from "@/lib/api";
import { PriceHistoryChart } from "@/components/PriceHistoryChart";
import Link from "next/link";
import { notFound } from "next/navigation";

export const dynamic = "force-dynamic";

export default async function ProductDetailPage({ params }: { params: { id: string } }) {
  let product: Awaited<ReturnType<typeof api.getProduct>>;
  let history: Awaited<ReturnType<typeof api.getPriceHistory>> = [];

  try {
    [product, history] = await Promise.all([
      api.getProduct(params.id),
      api.getPriceHistory(params.id, 30),
    ]);
  } catch {
    notFound();
  }

  const discount =
    product!.original_price && product!.current_price
      ? Math.round((1 - product!.current_price / product!.original_price) * 100)
      : null;

  return (
    <div className="max-w-2xl">
      <Link href="/products" className="text-gray-500 hover:text-white text-sm mb-4 block">
        ← Productos
      </Link>
      <h1 className="text-2xl font-bold mb-2">{product!.name}</h1>
      <div className="text-gray-500 text-sm mb-6">{product!.sku}</div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-6">
        <div className="flex items-center gap-6">
          <div>
            <div className="text-4xl font-bold text-green-400">
              ${product!.current_price?.toFixed(2) ?? "—"}
            </div>
            {product!.original_price && (
              <div className="text-gray-500 line-through mt-1">
                ${product!.original_price.toFixed(2)}
              </div>
            )}
          </div>
          {discount && discount > 0 && (
            <span className="bg-green-900/50 text-green-400 text-lg font-bold rounded-full px-4 py-1">
              -{discount}%
            </span>
          )}
        </div>
        <div className="mt-4 flex gap-3 flex-wrap">
          <a
            href={product!.url}
            target="_blank"
            rel="noopener noreferrer"
            className="bg-purple-600 hover:bg-purple-700 text-white text-sm px-4 py-2 rounded-lg transition-colors"
          >
            Ver en tienda →
          </a>
          <span className={`text-sm px-3 py-2 rounded-lg ${product!.in_stock ? "bg-green-900/30 text-green-400" : "bg-red-900/30 text-red-400"}`}>
            {product!.in_stock ? "En stock" : "Sin stock"}
          </span>
        </div>
      </div>

      <PriceHistoryChart history={history} />
    </div>
  );
}
