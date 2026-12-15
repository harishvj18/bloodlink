"use client";

import { useCallback, useEffect, useState } from "react";
import { api, withQuery } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatWhen } from "@/utils/constants";
import { Card, EmptyState, PageSkeletons, inputClass } from "@/components/ui";

const ACTIONS = [
  "",
  "hospital_verification",
  "donation_verification",
  "account_status_changed",
  "settings_updated",
  "login_failed",
  "login_locked",
];

const TARGET_TYPES = ["", "hospital", "donation", "user", "settings"];

export default function AdminAuditPage() {
  const { push } = useToast();
  const [items, setItems] = useState(null);
  const [filters, setFilters] = useState({ action: "", target_type: "" });

  const load = useCallback(() => {
    api(withQuery("/admin/audit", filters))
      .then(setItems)
      .catch((error) => push(error.message, "error"));
  }, [filters, push]);

  useEffect(() => {
    load();
  }, [load]);

  if (!items) return <PageSkeletons />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Security & audit log</h1>
        <p className="mt-1 text-sm text-slate-600">
          Tracks hospital verifications, donation verifications, account suspensions, settings updates, and failed/locked logins.
        </p>
      </div>

      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-2 md:max-w-lg">
          <select
            className={inputClass}
            value={filters.action}
            onChange={(e) => setFilters((c) => ({ ...c, action: e.target.value }))}
          >
            {ACTIONS.map((a) => (
              <option key={a || "all"} value={a}>
                {a ? a.replaceAll("_", " ") : "All actions"}
              </option>
            ))}
          </select>
          <select
            className={inputClass}
            value={filters.target_type}
            onChange={(e) => setFilters((c) => ({ ...c, target_type: e.target.value }))}
          >
            {TARGET_TYPES.map((t) => (
              <option key={t || "all"} value={t}>
                {t ? `Target: ${t}` : "All targets"}
              </option>
            ))}
          </select>
        </div>
      </Card>

      {items.length === 0 ? (
        <EmptyState title="No audit events match" body="Security and administrative actions will appear here." />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Action</th>
                  <th className="px-4 py-3 font-medium">Actor</th>
                  <th className="px-4 py-3 font-medium">Target</th>
                  <th className="px-4 py-3 font-medium">Detail</th>
                  <th className="px-4 py-3 font-medium">IP</th>
                  <th className="px-4 py-3 font-medium">Time</th>
                </tr>
              </thead>
              <tbody>
                {items.map((row) => (
                  <tr key={row.id} className="border-t border-slate-100">
                    <td className="px-4 py-3 font-semibold capitalize text-[#0F172A]">
                      {row.action.replaceAll("_", " ")}
                    </td>
                    <td className="px-4 py-3 text-slate-600">
                      {row.actor_email || (row.actor_id ? `User #${row.actor_id}` : "System / Anonymous")}
                    </td>
                    <td className="px-4 py-3 text-slate-600">
                      {row.target_type}
                      {row.target_id ? ` #${row.target_id}` : ""}
                    </td>
                    <td className="px-4 py-3 text-slate-600">{row.detail || "—"}</td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">{row.ip || "—"}</td>
                    <td className="px-4 py-3 text-xs text-slate-500">{formatWhen(row.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
