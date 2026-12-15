"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { Button, Card, Field, PageSkeletons, StatusBadge, inputClass } from "@/components/ui";

export default function HospitalProfilePage() {
  const { refresh } = useAuth();
  const { push } = useToast();
  const [form, setForm] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/hospital/profile")
      .then((profile) => {
        setForm({
          name: profile.name,
          phone: profile.phone,
          hospital_name: profile.hospital_name,
          license_no: profile.license_no,
          address: profile.address,
          city: profile.city,
          lat: profile.lat ?? "",
          lng: profile.lng ?? "",
          contact_person: profile.contact_person,
          verification_status: profile.verification_status,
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
        push("Hospital coordinates filled", "success");
      },
      () => push("Unable to read browser location", "error")
    );
  }

  async function onSubmit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      await api("/hospital/profile", {
        method: "PUT",
        body: {
          name: form.name.trim(),
          phone: form.phone.trim(),
          hospital_name: form.hospital_name.trim(),
          license_no: form.license_no.trim(),
          address: form.address.trim(),
          city: form.city.trim(),
          lat: form.lat === "" ? null : Number(form.lat),
          lng: form.lng === "" ? null : Number(form.lng),
          contact_person: form.contact_person.trim(),
        },
      });
      await refresh();
      push("Hospital profile updated", "success");
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (!form) return <PageSkeletons />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Hospital profile</h1>
          <p className="mt-1 text-sm text-slate-600">
            Keep hospital address, coordinates (used for distance search) and contact details up to date.
          </p>
        </div>
        <StatusBadge value={form.verification_status} />
      </div>

      <Card className="p-6">
        <form onSubmit={onSubmit} className="grid gap-4 sm:grid-cols-2">
          <Field label="Hospital name">
            <input className={inputClass} required value={form.hospital_name} onChange={(e) => set("hospital_name", e.target.value)} />
          </Field>
          <Field label="License / registration number">
            <input className={inputClass} required value={form.license_no} onChange={(e) => set("license_no", e.target.value)} />
          </Field>
          <Field label="Account holder name">
            <input className={inputClass} required value={form.name} onChange={(e) => set("name", e.target.value)} />
          </Field>
          <Field label="Authorized contact person">
            <input className={inputClass} required value={form.contact_person} onChange={(e) => set("contact_person", e.target.value)} />
          </Field>
          <Field label="Phone">
            <input className={inputClass} required minLength={8} value={form.phone} onChange={(e) => set("phone", e.target.value)} />
          </Field>
          <Field label="City">
            <input className={inputClass} required value={form.city} onChange={(e) => set("city", e.target.value)} />
          </Field>
          <div className="sm:col-span-2">
            <Field label="Hospital address">
              <input className={inputClass} required value={form.address} onChange={(e) => set("address", e.target.value)} />
            </Field>
          </div>
          <Field label="Latitude (for distance search)">
            <input className={inputClass} type="number" step="any" value={form.lat} onChange={(e) => set("lat", e.target.value)} />
          </Field>
          <Field label="Longitude (for distance search)">
            <input className={inputClass} type="number" step="any" value={form.lng} onChange={(e) => set("lng", e.target.value)} />
          </Field>
          <div className="sm:col-span-2 flex flex-wrap justify-between gap-3">
            <Button type="button" variant="secondary" onClick={detectLocation}>
              Use current browser location
            </Button>
            <Button type="submit" disabled={busy}>
              {busy ? "Saving..." : "Save profile"}
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
