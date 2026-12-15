"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { blockedMessage } from "@/utils/constants";
import { Card, PageSkeletons, StatusBadge } from "@/components/ui";

const copy = {
  pending: {
    title: "Verification is pending",
    body: "An administrator still needs to approve this hospital. Donor search and emergency requests stay closed until then.",
  },
  verified: {
    title: "Hospital verified",
    body: "This account can search donors and create emergency requests. Results never include donor phone numbers, emails or street addresses.",
  },
  rejected: {
    title: "Verification was rejected",
    body: "Donor search and emergency requests stay unavailable. Contact your administrator if the license details need another review.",
  },
};

export default function VerificationPage() {
  const { push } = useToast();
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    api("/hospital/profile")
      .then(setProfile)
      .catch((error) => push(error.message, "error"));
  }, [push]);

  if (!profile) return <PageSkeletons />;
  const text = copy[profile.verification_status] || copy.pending;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Verification status</h1>
        <p className="mt-1 text-sm text-slate-600">{profile.hospital_name}</p>
      </div>
      <Card className="p-6">
        <StatusBadge value={profile.verification_status} />
        <h2 className="mt-4 text-xl font-semibold text-[#0F172A]">{text.title}</h2>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">{text.body}</p>
        {profile.verification_status !== "verified" ? (
          <p className="mt-4 rounded-xl bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-950">
            {blockedMessage(profile.verification_status)}
          </p>
        ) : null}
        <dl className="mt-6 grid gap-4 text-sm sm:grid-cols-2">
          <div>
            <dt className="text-slate-500">License</dt>
            <dd className="font-medium text-slate-900">{profile.license_no}</dd>
          </div>
          <div>
            <dt className="text-slate-500">City</dt>
            <dd className="font-medium text-slate-900">{profile.city}</dd>
          </div>
          <div>
            <dt className="text-slate-500">Address</dt>
            <dd className="font-medium text-slate-900">{profile.address}</dd>
          </div>
          <div>
            <dt className="text-slate-500">Contact person</dt>
            <dd className="font-medium text-slate-900">{profile.contact_person}</dd>
          </div>
        </dl>
      </Card>
    </div>
  );
}
