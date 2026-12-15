"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import Disclaimer from "@/components/Disclaimer";
import { API_URL } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { Button, Card, Field, inputClass } from "@/components/ui";

const TARGETS = [
  { value: "/qr", label: "Emergency QR Portal (/qr)" },
  { value: "/hospital/search", label: "Hospital Donor Discovery (/hospital/search)" },
  { value: "/register", label: "Donor & Hospital Registration (/register)" },
  { value: "/verify", label: "Certificate Verification (/verify)" },
];

export default function QrAccessPage() {
  const { push } = useToast();
  const router = useRouter();
  const [target, setTarget] = useState("/hospital/search");
  const [scanInput, setScanInput] = useState("");
  const [scanError, setScanError] = useState("");

  const qrImageUrl = `${API_URL}/public/qr?target=${encodeURIComponent(target)}`;

  async function downloadQr() {
    try {
      const response = await fetch(qrImageUrl);
      if (!response.ok) throw new Error("Failed to generate QR image");
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `bloodlink-qr-${target.replaceAll("/", "-") || "portal"}.png`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      push("QR code downloaded", "success");
    } catch (error) {
      push(error.message, "error");
    }
  }

  async function onScanImage(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setScanError("");
    if (typeof window === "undefined" || !("BarcodeDetector" in window)) {
      setScanError("In-browser QR image decoding requires Chromium's BarcodeDetector API. Enter a certificate reference below instead.");
      return;
    }
    try {
      const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
      const bitmap = await createImageBitmap(file);
      const codes = await detector.detect(bitmap);
      if (!codes.length) {
        setScanError("No QR code detected in that image.");
        return;
      }
      const raw = codes[0].rawValue;
      setScanInput(raw);
      handleScannedValue(raw);
    } catch {
      setScanError("Could not decode QR image in this browser.");
    }
  }

  function handleScannedValue(raw) {
    const trimmed = raw.trim();
    if (!trimmed) return;
    if (trimmed.includes("/verify/")) {
      const code = trimmed.split("/verify/").pop();
      router.push(`/verify/${encodeURIComponent(code)}`);
      return;
    }
    if (trimmed.startsWith("/")) {
      router.push(trimmed);
      return;
    }
    router.push(`/verify/${encodeURIComponent(trimmed)}`);
  }

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <main className="mx-auto max-w-5xl space-y-8 px-4 py-12 sm:px-6">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wider text-[#DC2626]">QR access</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-[#0F172A]">
            Emergency QR Code Portal
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
            Generate and download official BloodLink QR codes for hospital reception desks or emergency posters. QR codes link only to application routes and never contain private donor data.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          <Card className="p-6">
            <h2 className="text-lg font-semibold text-[#0F172A]">Generate & download QR</h2>
            <div className="mt-4 space-y-4">
              <Field label="Destination route">
                <select className={inputClass} value={target} onChange={(e) => setTarget(e.target.value)}>
                  {TARGETS.map((item) => (
                    <option key={item.value} value={item.value}>{item.label}</option>
                  ))}
                </select>
              </Field>
              <div className="flex flex-col items-center rounded-2xl border border-slate-200 bg-slate-50 p-6">
                <img
                  src={qrImageUrl}
                  alt={`BloodLink QR code for ${target}`}
                  className="h-52 w-52 rounded-xl border border-slate-200 bg-white p-2"
                />
                <p className="mt-3 text-xs text-slate-500">Target: {target}</p>
              </div>
              <div className="flex flex-wrap gap-3">
                <Button onClick={downloadQr}>Download PNG</Button>
                <Link href={target}>
                  <Button variant="secondary">Open destination</Button>
                </Link>
              </div>
            </div>
          </Card>

          <Card className="space-y-5 p-6">
            <div>
              <h2 className="text-lg font-semibold text-[#0F172A]">Scan or enter verification code</h2>
              <p className="mt-1 text-sm text-slate-600">
                Upload a BloodLink certificate QR image or enter a certificate number to verify authenticity.
              </p>
            </div>
            <Field label="Upload QR code image (supported browsers)">
              <input
                type="file"
                accept="image/*"
                onChange={onScanImage}
                className="block w-full text-sm text-slate-600 file:mr-3 file:rounded-xl file:border-0 file:bg-slate-100 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-slate-800 hover:file:bg-slate-200"
              />
            </Field>
            {scanError ? (
              <p className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                {scanError}
              </p>
            ) : null}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleScannedValue(scanInput);
              }}
              className="space-y-3 border-t border-slate-100 pt-4"
            >
              <Field label="Or paste certificate number / token">
                <input
                  className={inputClass}
                  placeholder="BL-20251102-0001-..."
                  value={scanInput}
                  onChange={(e) => setScanInput(e.target.value)}
                />
              </Field>
              <Button type="submit" variant="navy">Verify code</Button>
            </form>
            <div className="border-t border-slate-100 pt-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">Quick actions</p>
              <div className="mt-3 flex flex-wrap gap-2">
                <Link href="/register"><Button variant="secondary">Donor registration</Button></Link>
                <Link href="/login"><Button variant="ghost">Sign in</Button></Link>
              </div>
            </div>
          </Card>
        </div>

        <Disclaimer />
      </main>
      <Footer />
    </div>
  );
}
