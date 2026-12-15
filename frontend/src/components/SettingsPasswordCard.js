"use client";

import { useState } from "react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { Button, Card, Field, inputClass } from "@/components/ui";

export default function SettingsPasswordCard() {
  const { push } = useToast();
  const [form, setForm] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [busy, setBusy] = useState(false);

  async function onSubmit(event) {
    event.preventDefault();
    if (form.new_password !== form.confirm_password) {
      push("New passwords do not match", "error");
      return;
    }
    setBusy(true);
    try {
      await api("/auth/password", {
        method: "PATCH",
        body: {
          current_password: form.current_password,
          new_password: form.new_password,
        },
      });
      setForm({ current_password: "", new_password: "", confirm_password: "" });
      push("Password updated", "success");
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-6">
      <h2 className="text-lg font-semibold text-[#0F172A]">Change password</h2>
      <p className="mt-1 text-sm text-slate-500">Use at least 8 characters for your new password.</p>
      <form onSubmit={onSubmit} className="mt-4 grid gap-4 sm:max-w-md">
        <Field label="Current password">
          <input
            type="password"
            required
            className={inputClass}
            value={form.current_password}
            onChange={(event) => setForm((c) => ({ ...c, current_password: event.target.value }))}
          />
        </Field>
        <Field label="New password">
          <input
            type="password"
            required
            minLength={8}
            className={inputClass}
            value={form.new_password}
            onChange={(event) => setForm((c) => ({ ...c, new_password: event.target.value }))}
          />
        </Field>
        <Field label="Confirm new password">
          <input
            type="password"
            required
            minLength={8}
            className={inputClass}
            value={form.confirm_password}
            onChange={(event) => setForm((c) => ({ ...c, confirm_password: event.target.value }))}
          />
        </Field>
        <div>
          <Button type="submit" disabled={busy}>
            {busy ? "Updating..." : "Update password"}
          </Button>
        </div>
      </form>
    </Card>
  );
}
