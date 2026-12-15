"use client";

import { useCallback, useEffect, useState } from "react";
import { api, withQuery } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { formatDate } from "@/utils/constants";
import { Button, Card, ConfirmDialog, EmptyState, PageSkeletons, StatusBadge, inputClass } from "@/components/ui";

export default function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const { push } = useToast();
  const [users, setUsers] = useState(null);
  const [filters, setFilters] = useState({ role: "", status: "", q: "" });
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api(withQuery("/admin/users", filters))
      .then(setUsers)
      .catch((error) => push(error.message, "error"));
  }, [filters, push]);

  useEffect(() => {
    load();
  }, [load]);

  async function confirm() {
    if (!pending) return;
    setBusy(true);
    try {
      await api(`/admin/users/${pending.id}/status`, {
        method: "PATCH",
        body: { status: pending.nextStatus },
      });
      push(`Account ${pending.nextStatus}`, "success");
      setPending(null);
      load();
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (!users) return <PageSkeletons />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">User management</h1>
        <p className="mt-1 text-sm text-slate-600">Manage donors, hospitals and administrators. Suspend suspicious accounts when needed.</p>
      </div>

      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <input
            className={inputClass}
            placeholder="Search name or email..."
            value={filters.q}
            onChange={(e) => setFilters((c) => ({ ...c, q: e.target.value }))}
          />
          <select className={inputClass} value={filters.role} onChange={(e) => setFilters((c) => ({ ...c, role: e.target.value }))}>
            <option value="">All roles</option>
            <option value="donor">Donor</option>
            <option value="hospital">Hospital</option>
            <option value="admin">Admin</option>
          </select>
          <select className={inputClass} value={filters.status} onChange={(e) => setFilters((c) => ({ ...c, status: e.target.value }))}>
            <option value="">All statuses</option>
            <option value="active">Active</option>
            <option value="suspended">Suspended</option>
          </select>
        </div>
      </Card>

      {users.length === 0 ? (
        <EmptyState title="No users found" body="Adjust your search or role filters." />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">User</th>
                  <th className="px-4 py-3 font-medium">Role</th>
                  <th className="px-4 py-3 font-medium">Details</th>
                  <th className="px-4 py-3 font-medium">Joined</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => {
                  const isSelf = currentUser?.id === u.id;
                  const nextStatus = u.status === "active" ? "suspended" : "active";
                  return (
                    <tr key={u.id} className="border-t border-slate-100">
                      <td className="px-4 py-3">
                        <p className="font-medium text-slate-900">{u.name}</p>
                        <p className="text-xs text-slate-500">{u.email} · {u.phone}</p>
                      </td>
                      <td className="px-4 py-3 capitalize text-slate-600">{u.role}</td>
                      <td className="px-4 py-3 text-slate-600">{u.detail || "—"}</td>
                      <td className="px-4 py-3 text-slate-600">{formatDate(u.created_at)}</td>
                      <td className="px-4 py-3"><StatusBadge value={u.status} /></td>
                      <td className="px-4 py-3">
                        <Button
                          variant={u.status === "active" ? "secondary" : "success"}
                          className="px-3 py-1.5"
                          disabled={isSelf}
                          onClick={() => setPending({ id: u.id, name: u.name, nextStatus })}
                        >
                          {u.status === "active" ? "Suspend" : "Activate"}
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <ConfirmDialog
        open={Boolean(pending)}
        title={pending?.nextStatus === "suspended" ? "Suspend account?" : "Activate account?"}
        body={`${pending?.name} will be ${pending?.nextStatus === "suspended" ? "blocked from logging in or using API endpoints" : "restored to active access"}.`}
        confirmLabel={pending?.nextStatus === "suspended" ? "Suspend" : "Activate"}
        onConfirm={confirm}
        onClose={() => setPending(null)}
        busy={busy}
      />
    </div>
  );
}
