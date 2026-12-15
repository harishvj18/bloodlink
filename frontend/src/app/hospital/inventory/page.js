"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { blockedMessage, formatRelativeTime, formatWhen } from "@/utils/constants";
import { Button, Card, EmptyState, PageSkeletons, StatusBadge, inputClass } from "@/components/ui";

export default function HospitalInventoryPage() {
  const { push } = useToast();
  const [profile, setProfile] = useState(null);
  const [rows, setRows] = useState([]);
  const [history, setHistory] = useState([]);
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = useCallback(() => {
    Promise.all([api("/hospital/profile"), api("/hospital/inventory"), api("/hospital/inventory/history")])
      .then(([p, inv, hist]) => {
        setProfile(p);
        setRows(inv);
        setHistory(hist);
      })
      .catch((err) => push(err.message, "error"))
      .finally(() => setLoading(false));
  }, [push]);

  useEffect(() => {
    load();
  }, [load]);

  function updateRow(bloodGroup, field, value) {
    setRows((current) =>
      current.map((r) => (r.blood_group === bloodGroup ? { ...r, [field]: value } : r))
    );
  }

  async function saveAll(event) {
    event.preventDefault();
    setSaving(true);
    try {
      const updated = await api("/hospital/inventory", {
        method: "PUT",
        body: {
          items: rows.map((r) => ({
            blood_group: r.blood_group,
            units: Math.max(0, Number(r.units) || 0),
            low_threshold: Math.max(0, Number(r.low_threshold) || 0),
            note: note.trim() || null,
          })),
        },
      });
      setRows(updated);
      setNote("");
      const hist = await api("/hospital/inventory/history");
      setHistory(hist);
      push("Blood bank inventory updated", "success");
    } catch (err) {
      push(err.message, "error");
    } finally {
      setSaving(false);
    }
  }

  if (loading || !profile) return <PageSkeletons />;

  const verified = profile.verification_status === "verified";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Blood bank inventory</h1>
        <p className="mt-1 text-sm text-slate-600">
          Manage stock for all 8 blood groups. Public /availability displays only status (In stock / Low / Out), never exact unit counts.
        </p>
      </div>

      {!verified ? (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-950">
          {blockedMessage(profile.verification_status)}
        </div>
      ) : (
        <Card className="overflow-hidden">
          <form onSubmit={saveAll}>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-4 py-3 font-medium">Blood group</th>
                    <th className="px-4 py-3 font-medium">Units</th>
                    <th className="px-4 py-3 font-medium">Low threshold</th>
                    <th className="px-4 py-3 font-medium">Status</th>
                    <th className="px-4 py-3 font-medium">Last updated</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.blood_group} className="border-t border-slate-100">
                      <td className="px-4 py-3 font-semibold text-[#DC2626]">{row.blood_group}</td>
                      <td className="px-4 py-3 w-36">
                        <input
                          type="number"
                          min={0}
                          max={10000}
                          className={inputClass}
                          value={row.units}
                          onChange={(e) => updateRow(row.blood_group, "units", e.target.value)}
                        />
                      </td>
                      <td className="px-4 py-3 w-36">
                        <input
                          type="number"
                          min={0}
                          max={1000}
                          className={inputClass}
                          value={row.low_threshold}
                          onChange={(e) => updateRow(row.blood_group, "low_threshold", e.target.value)}
                        />
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge value={row.status} />
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500">
                        {row.updated_at ? formatRelativeTime(row.updated_at) : "Not updated yet"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 bg-slate-50/50 px-4 py-4">
              <input
                className={`${inputClass} sm:max-w-sm`}
                placeholder="Optional audit note (e.g. Morning blood bank count)"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
              <Button type="submit" disabled={saving}>
                {saving ? "Saving..." : "Save inventory"}
              </Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="p-5">
        <h2 className="text-lg font-semibold text-[#0F172A]">Stock history log</h2>
        {history.length === 0 ? (
          <div className="mt-4">
            <EmptyState title="No stock changes recorded yet" body="Updates to any blood group appear here for audit." />
          </div>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-3 py-2 font-medium">Group</th>
                  <th className="px-3 py-2 font-medium">Change</th>
                  <th className="px-3 py-2 font-medium">Threshold</th>
                  <th className="px-3 py-2 font-medium">Note</th>
                  <th className="px-3 py-2 font-medium">Time</th>
                </tr>
              </thead>
              <tbody>
                {history.map((log) => (
                  <tr key={log.id} className="border-t border-slate-100">
                    <td className="px-3 py-2 font-semibold text-[#DC2626]">{log.blood_group}</td>
                    <td className="px-3 py-2 text-slate-700">
                      {log.previous_units} → <span className="font-semibold">{log.new_units}</span> units
                    </td>
                    <td className="px-3 py-2 text-slate-600">{log.low_threshold}</td>
                    <td className="px-3 py-2 text-slate-600">{log.note || "—"}</td>
                    <td className="px-3 py-2 text-xs text-slate-500">{formatWhen(log.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
