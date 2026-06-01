import { api } from "@/lib/api";
import { CouponCard } from "@/components/CouponCard";

export const dynamic = "force-dynamic";

export default async function CouponsPage() {
  let coupons: Awaited<ReturnType<typeof api.getCoupons>> = [];
  try { coupons = await api.getCoupons(); } catch {}

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Cupones Activos ({coupons.length})</h1>
      {coupons.length === 0 ? (
        <p className="text-gray-500 text-sm">
          Sin cupones activos. Se detectarán automáticamente cuando corran los scrapers.
        </p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {coupons.map((c) => <CouponCard key={c.id} coupon={c} />)}
        </div>
      )}
    </div>
  );
}
