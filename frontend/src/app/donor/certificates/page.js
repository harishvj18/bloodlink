"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, downloadFile } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatDate } from "@/utils/constants";
import { Button, Card, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";

export default function DonorCertificatesPage() {
  const { push } = useToast();
  const [items, setItems] = useState(null);
  const [busyId, setBusyId] = useState(null);

  useEffect(() => {
    api("/donor/certificates")
      .then(setItems)
      .catch((error) => push(error.message, "error"));
  }, [push]);

  async function download(cert) {
    setBusyId(cert.id);
    try {
      await downloadFile(`/donor/certificates/${cert.id}/download`, `${cert.certificate_number}.pdf`);
      push("Certificate PDF downloaded", "success");
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusyId(null);
    }
  }

  if (!items) return <PageSkeletons />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Digital certificates</h1>
        <p className="mt-1 text-sm text-slate-600">
          Certificates are issued exclusively for verified donation records and include a QR code for public verification.
        </p>
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="No certificates yet"
          body="Once a hospital or administrator verifies a donation record, your downloadable PDF certificate will appear here."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {items.map((cert) => (
            <Card key={cert.id} className="p-6 space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-mono text-xs text-slate-500">{cert.certificate_number}</p>
                  <h2 className="mt-1 text-lg font-semibold text-[#0F172A]">{cert.hospital_name}</h2>
                  <p className="text-sm text-slate-500">
                    {formatDate(cert.donation_date)} · {cert.blood_group}
                  </p>
                </div>
                <StatusBadge value="verified" />
              </div>
              {cert.is_demo ? (
                <p className="text-xs font-medium text-amber-800">Sample certificate (demo record)</p>
              ) : null}
              <div className="flex flex-wrap gap-2">
                <Button onClick={() => download(cert)} disabled={busyId === cert.id}>
                  {busyId === cert.id ? "Generating..." : "Download PDF"}
                </Button>
                <Link href={`/verify/${cert.verification_token}`}>
                  <Button variant="secondary">Public verification</Button>
                </Link>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
