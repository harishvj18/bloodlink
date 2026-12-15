"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import Disclaimer from "@/components/Disclaimer";
import { api } from "@/services/api";
import { formatDate } from "@/utils/constants";
import { Button, Card, PageSkeletons, StatusBadge } from "@/components/ui";

export default function VerifyCodePage() {
  const params = useParams();
  const code = decodeURIComponent(String(params?.code || ""));
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!code) return;
    api(`/public/certificates/verify/${encodeURIComponent(code)}`, { auth: false })
      .then(setResult)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [code]);

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <main className="mx-auto max-w-2xl space-y-6 px-4 py-14 sm:px-6">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Certificate Verification</h1>
          <Link href="/verify" className="text-sm font-semibold text-[#DC2626] hover:underline">
            Check another
          </Link>
        </div>

        {loading ? (
          <PageSkeletons />
        ) : error ? (
          <Card className="p-6">
            <StatusBadge value="rejected" />
            <h2 className="mt-3 text-lg font-semibold text-[#0F172A]">Certificate could not be verified</h2>
            <p className="mt-2 text-sm text-slate-600">{error}</p>
            <div className="mt-5">
              <Link href="/verify"><Button variant="secondary">Try again</Button></Link>
            </div>
          </Card>
        ) : (
          <Card className="p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">Certificate Reference</p>
                <p className="mt-1 font-mono text-base font-semibold text-[#0F172A]">{result.certificate_number}</p>
              </div>
              <StatusBadge value={result.valid ? "verified" : result.verification_status} />
            </div>
            {result.is_demo ? (
              <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs font-medium text-amber-900">
                Sample demo record — generated from seeded demo data.
              </div>
            ) : null}
            <dl className="grid gap-4 sm:grid-cols-2 text-sm">
              <div>
                <dt className="text-slate-500">Donor name</dt>
                <dd className="mt-1 font-semibold text-[#0F172A]">{result.donor_display_name}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Blood group</dt>
                <dd className="mt-1 font-semibold text-[#DC2626]">{result.blood_group}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Issuing hospital</dt>
                <dd className="mt-1 font-semibold text-[#0F172A]">
                  {result.hospital_name} {result.hospital_city ? `(${result.hospital_city})` : ""}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">Verified donation date</dt>
                <dd className="mt-1 font-semibold text-[#0F172A]">{formatDate(result.donation_date)}</dd>
              </div>
            </dl>
          </Card>
        )}

        <Disclaimer />
      </main>
      <Footer />
    </div>
  );
}
