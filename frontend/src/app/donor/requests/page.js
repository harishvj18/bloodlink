"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useDonorLocation } from "@/context/LocationShareContext";
import { useToast } from "@/context/ToastContext";
import AcceptRequestDialog from "@/components/AcceptRequestDialog";
import DonorLocationBanner from "@/components/DonorLocationBanner";
import { Button, Card, ConfirmDialog, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";
import { formatWhen } from "@/utils/constants";

export default function DonorRequestsPage() {
  const { push } = useToast();
  const { session, startSharing, stopSharing, syncWithRequests } = useDonorLocation();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/donor/requests")
      .then((rows) => {
        setRequests(rows);
        syncWithRequests(rows);
      })
      .catch((error) => push(error.message, "error"))
      .finally(() => setLoading(false));
  }, [push, syncWithRequests]);

  async function submitDecision(statusValue, shareLocation = false) {
    if (!pending) return;
    setBusy(true);
    try {
      const updated = await api(`/donor/requests/${pending.id}/respond`, {
        method: "POST",
        body: { status: statusValue, share_location: shareLocation },
      });
      setRequests((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      if (statusValue === "accepted" && shareLocation) {
        startSharing(pending.id, pending.hospitalName || updated.hospital_name);
      } else if (session?.requestId === pending.id) {
        await stopSharing(pending.id);
      }
      push(
        statusValue === "accepted" ? "Response recorded as accepted" : "Response recorded as declined",
        "success"
      );
      setPending(null);
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <PageSkeletons />;
  const reminder = requests.find((r) => r.donor_recently_donated)?.donor_eligibility_reminder;

  return (
    <div className="space-y-6">
      <DonorLocationBanner />
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Emergency requests</h1>
          <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-600">
            These are active requests matching your blood group and city. Accepting tells the hospital you want to respond. It does not confirm medical eligibility.
          </p>
        </div>
        <Link href="/donor/responses">
          <Button variant="secondary">My response history</Button>
        </Link>
      </div>
      {reminder ? (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950">
          <span className="font-semibold">{reminder}.</span> Eligibility is decided by healthcare professionals.
        </div>
      ) : null}
      {requests.length === 0 ? (
        <EmptyState
          title="No matching requests"
          body="When a verified hospital posts an open request for your blood group and city, it will show up here."
        />
      ) : (
        <div className="space-y-4">
          {requests.map((request) => (
            <Card key={request.id} className="p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <Link href={`/donor/requests/${request.id}`} className="text-lg font-semibold text-[#0F172A] hover:text-[#DC2626]">
                    {request.title}
                  </Link>
                  <p className="mt-1 text-sm text-slate-500">
                    {request.hospital_name} · {request.city}{request.area ? ` (${request.area})` : ""} · {formatWhen(request.created_at)}
                  </p>
                </div>
                <div className="flex gap-2">
                  <StatusBadge value={request.urgency} />
                  <StatusBadge value={request.status} />
                </div>
              </div>
              <p className="mt-3 text-sm leading-6 text-slate-600">{request.description}</p>
              <p className="mt-3 text-sm text-slate-700">
                <span className="font-semibold">{request.blood_group}</span> · {request.units} units
              </p>
              <div className="mt-4 flex flex-wrap items-center gap-2">
                {request.my_response ? <StatusBadge value={request.my_response} /> : null}
                <Button
                  variant="success"
                  onClick={() => setPending({ id: request.id, status: "accepted", hospitalName: request.hospital_name })}
                >
                  Accept
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => setPending({ id: request.id, status: "declined", hospitalName: request.hospital_name })}
                >
                  Decline
                </Button>
                <Link href={`/donor/requests/${request.id}`}>
                  <Button variant="ghost">Details & timeline</Button>
                </Link>
              </div>
            </Card>
          ))}
        </div>
      )}
      <AcceptRequestDialog
        open={pending?.status === "accepted"}
        hospitalName={pending?.hospitalName}
        onAcceptAndShare={() => submitDecision("accepted", true)}
        onAcceptOnly={() => submitDecision("accepted", false)}
        onClose={() => setPending(null)}
        busy={busy}
      />
      <ConfirmDialog
        open={pending?.status === "declined"}
        title="Decline this request?"
        body="This records your response for the hospital. Any active location sharing for this request will stop."
        confirmLabel="Decline"
        onConfirm={() => submitDecision("declined", false)}
        onClose={() => setPending(null)}
        busy={busy}
      />
    </div>
  );
}
