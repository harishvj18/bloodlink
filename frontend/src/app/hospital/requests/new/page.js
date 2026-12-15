"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { BLOOD_GROUPS, blockedMessage } from "@/utils/constants";
import { Button, Card, Field, PageSkeletons, inputClass } from "@/components/ui";

export default function NewRequestPage() {
  const { push } = useToast();
  const router = useRouter();
  const [profile, setProfile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    title: "",
    blood_group: "O+",
    units: 1,
    urgency: "urgent",
    city: "",
    area: "",
    contact_info: "",
    description: "",
  });

  useEffect(() => {
    api("/hospital/profile")
      .then((next) => {
        setProfile(next);
        setForm((current) => ({ ...current, city: next.city || "" }));
      })
      .catch((error) => push(error.message, "error"));
  }, [push]);

  function set(key, value) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function onSubmit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const created = await api("/hospital/requests", {
        method: "POST",
        body: {
          title: form.title.trim(),
          blood_group: form.blood_group,
          units: Number(form.units),
          urgency: form.urgency,
          city: form.city.trim(),
          area: form.area.trim() || null,
          contact_info: form.contact_info.trim() || null,
          description: form.description.trim(),
        },
      });
      push("Request posted", "success");
      router.push(`/hospital/requests/${created.id}`);
    } catch (error) {
      push(error.message, "error");
      setBusy(false);
    }
  }

  if (!profile) return <PageSkeletons />;
  if (profile.verification_status !== "verified") {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold text-[#0F172A]">Create request</h1>
        <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-950">
          {blockedMessage(profile.verification_status)}
        </div>
        <Link href="/hospital/verification" className="text-sm font-semibold text-[#DC2626]">View verification status</Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Create emergency request</h1>
        <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-600">
          Matching available donors in the target city are notified automatically. Posting a request does not confirm medical eligibility.
        </p>
      </div>
      <Card className="p-6">
        <form onSubmit={onSubmit} className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <Field label="Title">
              <input className={inputClass} required value={form.title} onChange={(event) => set("title", event.target.value)} />
            </Field>
          </div>
          <Field label="Blood group">
            <select className={inputClass} value={form.blood_group} onChange={(event) => set("blood_group", event.target.value)}>
              {BLOOD_GROUPS.map((group) => (
                <option key={group}>{group}</option>
              ))}
            </select>
          </Field>
          <Field label="Units">
            <input className={inputClass} type="number" min={1} max={50} required value={form.units} onChange={(event) => set("units", event.target.value)} />
          </Field>
          <Field label="Urgency">
            <select className={inputClass} value={form.urgency} onChange={(event) => set("urgency", event.target.value)}>
              <option value="critical">Critical</option>
              <option value="urgent">Urgent</option>
              <option value="normal">Normal</option>
            </select>
          </Field>
          <Field label="City">
            <input className={inputClass} required value={form.city} onChange={(event) => set("city", event.target.value)} />
          </Field>
          <Field label="Area / Ward (optional)">
            <input className={inputClass} value={form.area} onChange={(event) => set("area", event.target.value)} placeholder="Residency Road" />
          </Field>
          <Field label="Authorized coordination contact (optional)">
            <input className={inputClass} value={form.contact_info} onChange={(event) => set("contact_info", event.target.value)} placeholder="Blood bank desk ext. 204" />
          </Field>
          <div className="sm:col-span-2">
            <Field label="Description">
              <textarea className={`${inputClass} min-h-28`} required value={form.description} onChange={(event) => set("description", event.target.value)} />
            </Field>
          </div>
          <div className="sm:col-span-2">
            <Button type="submit" disabled={busy}>{busy ? "Posting..." : "Post request"}</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
