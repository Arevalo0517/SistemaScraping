"use client";
import { Coupon } from "@/lib/api";

export function CouponCard({ coupon }: { coupon: Coupon }) {
  const discount =
    coupon.discount_type === "percent"
      ? `${coupon.discount_value.toFixed(0)}% off`
      : `$${coupon.discount_value.toFixed(0)} off`;

  const expiry = coupon.expires_at
    ? new Date(coupon.expires_at).toLocaleDateString("es", {
        day: "numeric",
        month: "short",
        year: "numeric",
      })
    : null;

  return (
    <div className="bg-gray-900 border border-red-900/50 rounded-xl p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-red-400 font-bold font-mono text-lg">{coupon.code}</div>
          {coupon.description && (
            <div className="text-sm text-gray-400 mt-1">{coupon.description}</div>
          )}
          <div className="text-xs text-gray-500 mt-1">
            {discount}
            {expiry && ` · hasta ${expiry}`}
          </div>
        </div>
        <button
          onClick={() => navigator.clipboard.writeText(coupon.code)}
          className="text-xs bg-red-900/50 text-red-300 px-3 py-1.5 rounded-lg hover:bg-red-800/50 transition-colors flex-shrink-0"
        >
          Copiar
        </button>
      </div>
    </div>
  );
}
