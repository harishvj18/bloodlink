"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, downloadFile } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatDate } from "@/utils/constants";
import { Button, Card, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";

export default function DonorDonationsPage() {
  const { push } = useToast();
  const [donations, setDonations] = useState(null);

  useEffect(() => {
    api("/donor/donations")
      .then(setDonations)
      .catch((error) => push(error.message, "error"));
  }, [push]);

  async function download(certId, certNumber) {
    try {
      await downloadFile(`/donor/certificates/${certId}/download`, `${certNumber}.pdf`);
      push("Certificate downloaded", "success");
    } catch (error) {
      push(error.message, "error");
    }
  }

  if (!donations) return <PageSkeletons />;

  const verifiedCount = donations.filter((d) => d.verification_status === "verified").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Donation history</h1>
          <p className="mt-1 text-sm text-slate-600">
            Total verified donations: <span className="font-semibold text-[#0F172A]">{verifiedCount}</span>. Only verified records increment your donation count and unlock certificates.
          </p>
        </div>
        <Link href="/donor/certificates"><Button variant="secondary">All certificates</Button></Link>
      </div>

      {donations.length === 0 ? (
        <EmptyState
          title="No donation records yet"
          body="Verified and pending donation records logged by hospitals appear here."
        />
      ) : (
        <div className="space-y-3">
          {donations.map((item) => (
            <Card key={item.id} className="p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-semibold text-[#0F172A]">{item.hospital_name}</h2>
                    <StatusBadge value={item.verification_status} />
                    {item.is_demo ? (
                      <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800">
                        Demo data
                      </span>
                    ) : null}
                  </div>
                  <p className="mt-1 text-sm text-slate-500">
                    {formatDate(item.donation_date)} · {item.blood_group} · {item.units} unit(s) · Ref {item.reference_code}
                  </p>
                  {item.notes ? <p className="mt-2 text-sm text-slate-600">{item.notes}</p> : null}
                </div>
                {item.verification_status === "verified" && item.certificate_id ? (
                  <Button onClick={() => download(item.certificate_id, item.certificate_number)}>
                    Download PDF
                  </Button>
                ) : null}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
