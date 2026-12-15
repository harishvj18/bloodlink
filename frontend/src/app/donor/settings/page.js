"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import SettingsPasswordCard from "@/components/SettingsPasswordCard";
import { Button, Card } from "@/components/ui";

const CHANNELS = [
  ["alert_in_app", "In-app notifications", "Receive emergency request alerts inside BloodLink."],
  ["alert_email", "Email alerts", "Opt in to email alerts for matching emergency requests."],
  ["alert_sms", "SMS alerts", "Opt in to SMS alerts for matching emergency requests."],
  ["alert_whatsapp", "WhatsApp alerts", "Opt in to WhatsApp alerts for matching emergency requests."],
];

export default function DonorSettingsPage() {
  const { user } = useAuth();
  const { push } = useToast();
  const [prefs, setPrefs] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api("/donor/alert-preferences")
      .then(setPrefs)
      .catch((error) => push(error.message, "error"));
  }, [push]);

  async function savePrefs(event) {
    event.preventDefault();
    if (!prefs) return;
    setSaving(true);
    try {
      const updated = await api("/donor/alert-preferences", {
        method: "PATCH",
        body: prefs,
      });
      setPrefs(updated);
      push("Alert preferences saved", "success");
    } catch (error) {
      push(error.message, "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Account settings</h1>
        <p className="mt-1 text-sm text-slate-600">Manage alert channels, security and donor account details.</p>
      </div>
      <Card className="p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-[#0F172A]">{user?.name}</p>
          <p className="text-sm text-slate-500">{user?.email} · {user?.phone}</p>
        </div>
        <Link href="/donor/profile"><Button variant="secondary">Edit donor profile</Button></Link>
      </Card>

      <Card className="p-6">
        <h2 className="text-lg font-semibold text-[#0F172A]">Alert channels</h2>
        <p className="mt-1 text-sm text-slate-500">
          Choose which channels receive matching emergency alerts. External channels are opt-in and rate-limited.
        </p>
        {!prefs ? (
          <p className="mt-4 text-sm text-slate-500">Loading preferences...</p>
        ) : (
          <form onSubmit={savePrefs} className="mt-4 space-y-3">
            {CHANNELS.map(([key, title, desc]) => (
              <label key={key} className="flex items-start gap-3 rounded-xl border border-slate-200 p-3.5 text-sm">
                <input
                  type="checkbox"
                  className="mt-1"
                  checked={Boolean(prefs[key])}
                  onChange={(e) => setPrefs((c) => ({ ...c, [key]: e.target.checked }))}
                />
                <span>
                  <span className="block font-semibold text-[#0F172A]">{title}</span>
                  <span className="block text-xs text-slate-500">{desc}</span>
                </span>
              </label>
            ))}
            <div className="pt-2">
              <Button type="submit" disabled={saving}>
                {saving ? "Saving..." : "Save alert preferences"}
              </Button>
            </div>
          </form>
        )}
      </Card>

      <SettingsPasswordCard />
    </div>
  );
}
