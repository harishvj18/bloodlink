"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import SettingsPasswordCard from "@/components/SettingsPasswordCard";
import { Button, Card, Field, inputClass } from "@/components/ui";

export default function AdminSettingsPage() {
  const { user } = useAuth();
  const { push } = useToast();
  const [cooldownDays, setCooldownDays] = useState(90);
  const [escalationMinutes, setEscalationMinutes] = useState(10);
  const [loadingSettings, setLoadingSettings] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api("/admin/settings")
      .then((res) => {
        setCooldownDays(res.cooldown_days);
        setEscalationMinutes(res.escalation_minutes);
      })
      .catch((err) => push(err.message, "error"))
      .finally(() => setLoadingSettings(false));
  }, [push]);

  async function saveSettings(event) {
    event.preventDefault();
    setSaving(true);
    try {
      const updated = await api("/admin/settings", {
        method: "PATCH",
        body: {
          cooldown_days: Number(cooldownDays),
          escalation_minutes: Number(escalationMinutes),
        },
      });
      setCooldownDays(updated.cooldown_days);
      setEscalationMinutes(updated.escalation_minutes);
      push("Platform settings saved", "success");
    } catch (err) {
      push(err.message, "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Admin settings</h1>
        <p className="mt-1 text-sm text-slate-600">Manage administrator credentials and platform-wide coordination settings.</p>
      </div>
      <Card className="p-6">
        <p className="text-sm font-semibold text-[#0F172A]">{user?.name}</p>
        <p className="text-sm text-slate-500">{user?.email} · Role: {user?.role}</p>
      </Card>
      <Card className="p-6">
        <h2 className="text-lg font-semibold text-[#0F172A]">Coordination & escalation settings</h2>
        <p className="mt-1 text-sm text-slate-500">
          Configure the eligibility reminder window and auto-escalation interval for critical requests with no accepted donor.
        </p>
        <form onSubmit={saveSettings} className="mt-4 grid gap-4 sm:grid-cols-2 sm:max-w-lg">
          <Field label="Cooldown reminder days">
            <input
              type="number"
              min={1}
              max={365}
              required
              disabled={loadingSettings}
              className={inputClass}
              value={cooldownDays}
              onChange={(e) => setCooldownDays(e.target.value)}
            />
          </Field>
          <Field label="Escalation interval (minutes)">
            <input
              type="number"
              min={1}
              max={1440}
              required
              disabled={loadingSettings}
              className={inputClass}
              value={escalationMinutes}
              onChange={(e) => setEscalationMinutes(e.target.value)}
            />
          </Field>
          <div className="sm:col-span-2">
            <Button type="submit" disabled={loadingSettings || saving}>
              {saving ? "Saving..." : "Save settings"}
            </Button>
          </div>
        </form>
      </Card>
      <SettingsPasswordCard />
    </div>
  );
}
