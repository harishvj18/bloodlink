"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { BLOOD_GROUPS, formatDate } from "@/utils/constants";
import { Button, Card, Field, PageSkeletons, inputClass } from "@/components/ui";

export default function DonorProfilePage() {
  const { refresh } = useAuth();
  const { push } = useToast();
  const [form, setForm] = useState(null);
  const [reliability, setReliability] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    Promise.all([api("/donor/profile"), api("/donor/feedback")])
      .then(([profile, rel]) => {
        setReliability(rel);
        setForm({
          name: profile.name,
          phone: profile.phone,
          blood_group: profile.blood_group,
          city: profile.city,
          area: profile.area,
          address: profile.address || "",
          lat: profile.lat ?? "",
          lng: profile.lng ?? "",
          available: profile.available,
          last_donation_date: profile.last_donation_date ? String(profile.last_donation_date).slice(0, 10) : "",
          email: profile.email,
        });
      })
      .catch((error) => push(error.message, "error"));
  }, [push]);

  function set(key, value) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  function detectLocation() {
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      push("Browser geolocation is not available", "error");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        set("lat", pos.coords.latitude.toFixed(5));
        set("lng", pos.coords.longitude.toFixed(5));
        push("Location coordinates filled", "success");
      },
      () => push("Unable to read browser location", "error")
    );
  }

  async function onSubmit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      await api("/donor/profile", {
        method: "PUT",
        body: {
          name: form.name.trim(),
          phone: form.phone.trim(),
          blood_group: form.blood_group,
          city: form.city.trim(),
          area: form.area.trim(),
          address: form.address.trim() || null,
          lat: form.lat === "" ? null : Number(form.lat),
          lng: form.lng === "" ? null : Number(form.lng),
          available: form.available,
          last_donation_date: form.last_donation_date || null,
        },
      });
      await refresh();
      push("Profile saved", "success");
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (!form) return <PageSkeletons />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Profile</h1>
        <p className="mt-1 text-sm text-slate-600">
          Hospitals can see your name, blood group, area, availability, distance and last donation date. They cannot see {form.email}, your phone or street address.
        </p>
      </div>
      <Card className="p-6">
        <form onSubmit={onSubmit} className="grid gap-4 sm:grid-cols-2">
          <Field label="Full name">
            <input className={inputClass} required value={form.name} onChange={(event) => set("name", event.target.value)} />
          </Field>
          <Field label="Phone">
            <input className={inputClass} required minLength={8} value={form.phone} onChange={(event) => set("phone", event.target.value)} />
          </Field>
          <Field label="Blood group">
            <select className={inputClass} value={form.blood_group} onChange={(event) => set("blood_group", event.target.value)}>
              {BLOOD_GROUPS.map((group) => (
                <option key={group}>{group}</option>
              ))}
            </select>
          </Field>
          <Field label="City">
            <input className={inputClass} required value={form.city} onChange={(event) => set("city", event.target.value)} />
          </Field>
          <Field label="Area">
            <input className={inputClass} required value={form.area} onChange={(event) => set("area", event.target.value)} />
          </Field>
          <Field label="Last donation date">
            <input className={inputClass} type="date" value={form.last_donation_date} onChange={(event) => set("last_donation_date", event.target.value)} />
          </Field>
          <div className="sm:col-span-2">
            <Field label="Private residential address (optional, never public)">
              <input className={inputClass} value={form.address} onChange={(event) => set("address", event.target.value)} />
            </Field>
          </div>
          <Field label="Latitude (optional)">
            <input className={inputClass} type="number" step="any" value={form.lat} onChange={(event) => set("lat", event.target.value)} />
          </Field>
          <Field label="Longitude (optional)">
            <input className={inputClass} type="number" step="any" value={form.lng} onChange={(event) => set("lng", event.target.value)} />
          </Field>
          <div className="sm:col-span-2 flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" checked={form.available} onChange={(event) => set("available", event.target.checked)} />
              Available for coordination
            </label>
            <Button type="button" variant="secondary" onClick={detectLocation}>
              Use current browser location
            </Button>
          </div>
          <div className="sm:col-span-2">
            <Button type="submit" disabled={busy}>{busy ? "Saving..." : "Save profile"}</Button>
          </div>
        </form>
      </Card>

      {reliability ? (
        <Card id="reliability" className="p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold text-[#0F172A]">Reliability & hospital feedback</h2>
              <p className="mt-1 text-sm text-slate-500">
                Computed from verified hospital ratings and your response rate. Hospitals see only your score band, never comments.
              </p>
            </div>
            {reliability.reliability_badge ? (
              <span className="rounded-full bg-green-50 px-3 py-1 text-xs font-semibold text-[#16A34A]">
                {reliability.reliability_badge}
              </span>
            ) : null}
          </div>
          <div className="grid gap-4 sm:grid-cols-4 text-sm">
            <div className="rounded-xl bg-slate-50 p-3">
              <p className="text-xs text-slate-500">Reliability score</p>
              <p className="mt-1 text-xl font-semibold text-[#0F172A]">
                {reliability.reliability_score != null ? `${reliability.reliability_score}%` : "N/A"}
              </p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <p className="text-xs text-slate-500">Response rate</p>
              <p className="mt-1 text-xl font-semibold text-[#0F172A]">
                {reliability.response_rate_percent != null ? `${reliability.response_rate_percent}%` : "N/A"}
              </p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <p className="text-xs text-slate-500">Avg punctuality</p>
              <p className="mt-1 text-xl font-semibold text-[#0F172A]">
                {reliability.avg_punctuality != null ? `${reliability.avg_punctuality} / 5` : "N/A"}
              </p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <p className="text-xs text-slate-500">Avg communication</p>
              <p className="mt-1 text-xl font-semibold text-[#0F172A]">
                {reliability.avg_communication != null ? `${reliability.avg_communication} / 5` : "N/A"}
              </p>
            </div>
          </div>
          {reliability.feedback_items.length > 0 ? (
            <ul className="divide-y divide-slate-100 text-sm">
              {reliability.feedback_items.map((fb) => (
                <li key={fb.id} className="py-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-[#0F172A]">{fb.hospital_name}</span>
                    <span className="text-xs text-slate-500">
                      Punctuality {fb.punctuality}/5 · Communication {fb.communication}/5 · {formatDate(fb.created_at)}
                    </span>
                  </div>
                  {fb.comment ? <p className="mt-1 text-slate-600">{fb.comment}</p> : null}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-500">No hospital feedback recorded yet.</p>
          )}
        </Card>
      ) : null}
    </div>
  );
}
