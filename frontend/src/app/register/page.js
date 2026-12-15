"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Navbar from "@/components/Navbar";
import Disclaimer from "@/components/Disclaimer";
import { Button, Field, inputClass } from "@/components/ui";
import { useAuth } from "@/context/AuthContext";
import { useI18n } from "@/context/I18nContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/services/api";
import { BLOOD_GROUPS, homeForRole } from "@/utils/constants";

const empty = {
  name: "",
  email: "",
  phone: "",
  password: "",
  confirm: "",
  blood_group: "O+",
  city: "",
  area: "",
  available: true,
  hospital_name: "",
  license_no: "",
  address: "",
  contact_person: "",
};

export default function RegisterPage() {
  const { user, loading, acceptSession } = useAuth();
  const { t } = useI18n();
  const { push } = useToast();
  const router = useRouter();
  const [role, setRole] = useState("donor");
  const [form, setForm] = useState(empty);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!loading && user) router.replace(homeForRole(user.role));
  }, [loading, user, router]);

  function set(key, value) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function onSubmit(event) {
    event.preventDefault();
    if (form.password !== form.confirm) {
      push("Passwords do not match", "error");
      return;
    }
    setBusy(true);
    try {
      const path = role === "donor" ? "/auth/register/donor" : "/auth/register/hospital";
      const body =
        role === "donor"
          ? {
              name: form.name.trim(),
              email: form.email.trim(),
              phone: form.phone.trim(),
              password: form.password,
              blood_group: form.blood_group,
              city: form.city.trim(),
              area: form.area.trim(),
              available: form.available,
            }
          : {
              name: form.name.trim(),
              email: form.email.trim(),
              phone: form.phone.trim(),
              password: form.password,
              hospital_name: form.hospital_name.trim(),
              license_no: form.license_no.trim(),
              address: form.address.trim(),
              city: form.city.trim(),
              contact_person: form.contact_person.trim(),
            };
      const data = await api(path, { method: "POST", body, auth: false });
      const next = acceptSession(data);
      push("Account created", "success");
      router.replace(homeForRole(next.role));
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <main className="mx-auto max-w-xl px-4 py-12">
        <h1 className="text-3xl font-semibold tracking-tight text-[#0F172A]">{t("auth.registerTitle")}</h1>
        <p className="mt-2 text-sm text-slate-600">{t("auth.registerSubtitle")}</p>
        <div className="mt-6 grid grid-cols-2 rounded-xl bg-slate-200/70 p-1">
          {["donor", "hospital"].map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => setRole(option)}
              className={`rounded-lg px-3 py-2 text-sm font-semibold capitalize ${
                role === option ? "bg-white text-[#0F172A] shadow-sm" : "text-slate-600"
              }`}
            >
              {option === "donor" ? t("auth.donorRole") : t("auth.hospitalRole")}
            </button>
          ))}
        </div>
        <form onSubmit={onSubmit} className="mt-4 space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
          <Field label={role === "donor" ? t("auth.fullName") : t("auth.yourName")}>
            <input className={inputClass} required value={form.name} onChange={(event) => set("name", event.target.value)} />
          </Field>
          <Field label={t("auth.email")}>
            <input className={inputClass} type="email" required value={form.email} onChange={(event) => set("email", event.target.value)} />
          </Field>
          <Field label={t("auth.phone")}>
            <input className={inputClass} required minLength={8} value={form.phone} onChange={(event) => set("phone", event.target.value)} />
          </Field>
          {role === "donor" ? (
            <>
              <Field label="Blood group">
                <select className={inputClass} value={form.blood_group} onChange={(event) => set("blood_group", event.target.value)}>
                  {BLOOD_GROUPS.map((group) => (
                    <option key={group}>{group}</option>
                  ))}
                </select>
              </Field>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="City">
                  <input className={inputClass} required value={form.city} onChange={(event) => set("city", event.target.value)} />
                </Field>
                <Field label="Area">
                  <input className={inputClass} required value={form.area} onChange={(event) => set("area", event.target.value)} />
                </Field>
              </div>
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" checked={form.available} onChange={(event) => set("available", event.target.checked)} />
                I am available for coordination
              </label>
            </>
          ) : (
            <>
              <Field label="Hospital name">
                <input className={inputClass} required value={form.hospital_name} onChange={(event) => set("hospital_name", event.target.value)} />
              </Field>
              <Field label="License number">
                <input className={inputClass} required value={form.license_no} onChange={(event) => set("license_no", event.target.value)} />
              </Field>
              <Field label="Address">
                <input className={inputClass} required value={form.address} onChange={(event) => set("address", event.target.value)} />
              </Field>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="City">
                  <input className={inputClass} required value={form.city} onChange={(event) => set("city", event.target.value)} />
                </Field>
                <Field label="Contact person">
                  <input className={inputClass} required value={form.contact_person} onChange={(event) => set("contact_person", event.target.value)} />
                </Field>
              </div>
            </>
          )}
          <Field label={t("auth.password")}>
            <input className={inputClass} type="password" required minLength={8} value={form.password} onChange={(event) => set("password", event.target.value)} />
          </Field>
          <p className="text-xs text-slate-500">
            {t("auth.passwordRule")}
          </p>
          <Field label={t("auth.confirmPassword")}>
            <input className={inputClass} type="password" required minLength={8} value={form.confirm} onChange={(event) => set("confirm", event.target.value)} />
          </Field>
          <Button type="submit" className="w-full" disabled={busy}>
            {busy ? t("common.loading") : t("auth.createAccount")}
          </Button>
          {role === "hospital" ? (
            <p className="text-sm leading-6 text-slate-500">
              New hospitals stay pending until an administrator approves them. Search and emergency requests stay locked until then.
            </p>
          ) : null}
          <Disclaimer />
        </form>
        <p className="mt-4 text-sm text-slate-600">
          {t("auth.alreadyRegistered")} <Link href="/login" className="font-semibold text-[#DC2626]">{t("common.login")}</Link>
        </p>
      </main>
    </div>
  );
}
