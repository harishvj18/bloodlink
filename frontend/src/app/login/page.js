"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Navbar from "@/components/Navbar";
import { Button, Field, inputClass } from "@/components/ui";
import { useAuth } from "@/context/AuthContext";
import { useI18n } from "@/context/I18nContext";
import { useToast } from "@/context/ToastContext";
import { homeForRole } from "@/utils/constants";

export default function LoginPage() {
  const { user, loading, login } = useAuth();
  const { t } = useI18n();
  const { push } = useToast();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!loading && user) router.replace(homeForRole(user.role));
  }, [loading, user, router]);

  async function onSubmit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const next = await login(email.trim(), password);
      push("Signed in", "success");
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
      <main className="mx-auto flex max-w-md flex-col px-4 py-16">
        <h1 className="text-3xl font-semibold tracking-tight text-[#0F172A]">{t("auth.loginTitle")}</h1>
        <p className="mt-2 text-sm text-slate-600">{t("auth.loginSubtitle")}</p>
        <form onSubmit={onSubmit} className="mt-8 space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
          <Field label={t("auth.email")}>
            <input className={inputClass} type="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
          </Field>
          <Field label={t("auth.password")}>
            <input className={inputClass} type="password" required value={password} onChange={(event) => setPassword(event.target.value)} />
          </Field>
          <Button type="submit" className="w-full" disabled={busy}>
            {busy ? t("auth.signingIn") : t("auth.signIn")}
          </Button>
        </form>
        <p className="mt-4 text-sm text-slate-600">
          {t("auth.newHere")} <Link href="/register" className="font-semibold text-[#DC2626]">{t("auth.createAccount")}</Link>
        </p>
      </main>
    </div>
  );
}
