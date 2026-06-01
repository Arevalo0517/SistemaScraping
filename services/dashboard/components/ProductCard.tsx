import Link from "next/link";
import { Product } from "@/lib/api";

export function ProductCard({ product }: { product: Product }) {
  const discount =
    product.original_price && product.current_price
      ? Math.round((1 - product.current_price / product.original_price) * 100)
      : null;

  return (
    <Link href={`/products/${product.id}`}>
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-4 hover:border-purple-500 transition-colors cursor-pointer h-full">
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0">
            <div className="font-medium text-sm truncate">{product.name}</div>
            <div className="text-xs text-gray-500 mt-1 truncate">{product.sku}</div>
          </div>
          <div className="text-right flex-shrink-0">
            <div className="text-green-400 font-bold">
              ${product.current_price?.toFixed(2) ?? "—"}
            </div>
            {product.original_price && (
              <div className="text-xs text-gray-500 line-through">
                ${product.original_price.toFixed(2)}
              </div>
            )}
          </div>
        </div>
        {discount && discount > 0 && (
          <div className="mt-3">
            <span className="bg-green-900/50 text-green-400 text-xs rounded-full px-2 py-0.5 font-bold">
              -{discount}%
            </span>
          </div>
        )}
        {!product.in_stock && (
          <div className="mt-2 text-xs text-red-500">Sin stock</div>
        )}
      </div>
    </Link>
  );
}
