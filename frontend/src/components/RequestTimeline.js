import { formatWhen } from "@/utils/constants";
import { StatusBadge } from "@/components/ui";

const STAGES = [
  { key: "open", label: "Open" },
  { key: "responses_received", label: "Responses" },
  { key: "in_progress", label: "In progress" },
  { key: "fulfilled", label: "Fulfilled" },
];

export default function RequestTimeline({ status, events = [], escalationLevel = 0 }) {
  const currentIndex = STAGES.findIndex((stage) => stage.key === status);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-semibold text-[#0F172A]">Request progress</p>
        <span
          className={`rounded-full px-3 py-1 text-xs font-semibold ${
            escalationLevel > 0 ? "bg-red-50 text-[#DC2626]" : "bg-slate-100 text-slate-600"
          }`}
        >
          Escalation level: {escalationLevel} / 3
        </span>
      </div>

      {status === "cancelled" ? (
        <div className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-700">
          This emergency request has been cancelled.
        </div>
      ) : (
        <div className="grid grid-cols-4 gap-2">
          {STAGES.map((stage, idx) => {
            const reached = currentIndex >= idx;
            return (
              <div key={stage.key} className="space-y-2">
                <div className={`h-2 rounded-full ${reached ? "bg-[#16A34A]" : "bg-slate-200"}`} />
                <p className={`text-xs font-semibold ${reached ? "text-[#0F172A]" : "text-slate-400"}`}>
                  {stage.label}
                </p>
              </div>
            );
          })}
        </div>
      )}

      <div>
        <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Activity timeline</h3>
        {events.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No timeline events recorded yet.</p>
        ) : (
          <ol className="mt-3 space-y-3 border-l-2 border-slate-200 pl-4">
            {events.map((ev) => (
              <li key={ev.id} className="relative">
                <span className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full bg-[#DC2626]" />
                <div className="flex flex-wrap items-center gap-2">
                  {ev.status_value ? <StatusBadge value={ev.status_value} /> : null}
                  {ev.event_type === "escalated" ? (
                    <span className="rounded-full bg-red-50 px-2 py-0.5 text-xs font-semibold text-[#DC2626]">
                      Escalation
                    </span>
                  ) : null}
                  <span className="text-xs text-slate-400">{formatWhen(ev.created_at)}</span>
                </div>
                <p className="mt-1 text-sm text-slate-700">{ev.description}</p>
              </li>
            ))}
          </ol>
        )}
      </div>
    </div>
  );
}
