import { api } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function AlertsPage() {
  let alerts: Awaited<ReturnType<typeof api.getAlerts>> = [];
  try { alerts = await api.getAlerts(); } catch {}

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Historial de Alertas ({alerts.length})</h1>
      {alerts.length === 0 ? (
        <p className="text-gray-500 text-sm">Sin alertas enviadas todavía.</p>
      ) : (
        <div className="flex flex-col gap-3">
          {alerts.map((a) => (
            <div key={a.id} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
              <div className="flex items-center gap-3">
                <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                  a.type === "historic_low"
                    ? "bg-yellow-900/50 text-yellow-400"
                    : "bg-green-900/50 text-green-400"
                }`}>
                  {a.type === "historic_low" ? "🏆 Mínimo" : "📉 Bajada"}
                </span>
                <div className="text-sm flex-1">{a.message.split("\n")[0]}</div>
                <div className="text-xs text-gray-600">
                  {a.sent_at ? new Date(a.sent_at).toLocaleString("es") : "—"}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
