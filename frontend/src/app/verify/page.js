"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import Disclaimer from "@/components/Disclaimer";
import { Button, Card, Field, inputClass } from "@/components/ui";

export default function VerifyIndexPage() {
  const router = useRouter();
  const [code, setCode] = useState("");

  function onSubmit(event) {
    event.preventDefault();
    const cleaned = code.trim();
    if (!cleaned) return;
    router.push(`/verify/${encodeURIComponent(cleaned)}`);
  }

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <main className="mx-auto max-w-xl space-y-6 px-4 py-16 sm:px-6">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wider text-[#DC2626]">Verification</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-[#0F172A]">Verify a donation certificate</h1>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            Enter a BloodLink certificate reference number (for example BL-YYYYMMDD-...) or open the link from a certificate QR code.
          </p>
        </div>
        <Card className="p-6">
          <form onSubmit={onSubmit} className="space-y-4">
            <Field label="Certificate number or verification token">
              <input
                className={inputClass}
                required
                placeholder="BL-20251102-0001-..."
                value={code}
                onChange={(event) => setCode(event.target.value)}
              />
            </Field>
            <Button type="submit">Check certificate</Button>
          </form>
        </Card>
        <Disclaimer />
      </main>
      <Footer />
    </div>
  );
}
