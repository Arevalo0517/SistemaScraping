import { Stats } from "@/lib/api";

export function StatsBar({ stats }: { stats: Stats }) {
  const items = [
    { label: "Productos", value: stats.total_products, color: "text-purple-400" },
    { label: "En Watchlist", value: stats.watchlist_count, color: "text-yellow-400" },
    { label: "Bajaron Hoy", value: stats.drops_today, color: "text-green-400" },
    { label: "Cupones Activos", value: stats.active_coupons, color: "text-red-400" },
  ];
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
      {items.map(({ label, value, color }) => (
        <div key={label} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
          <div className="text-xs text-gray-500 uppercase tracking-wide mb-1">{label}</div>
          <div className={`text-3xl font-bold ${color}`}>{value}</div>
        </div>
      ))}
    </div>
  );
}
