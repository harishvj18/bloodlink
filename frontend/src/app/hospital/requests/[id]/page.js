"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatSecondsAgo, formatWhen } from "@/utils/constants";
import RequestTimeline from "@/components/RequestTimeline";
import { Button, Card, EmptyState, Field, Modal, PageSkeletons, StatusBadge, inputClass } from "@/components/ui";

const DonorLocationsMap = dynamic(() => import("@/components/DonorLocationsMap"), {
  ssr: false,
  loading: () => <div className="h-80 w-full animate-pulse rounded-2xl bg-slate-200/80" />,
});

const STATUS_ACTIONS = [
  { value: "in_progress", label: "Mark in progress" },
  { value: "fulfilled", label: "Mark fulfilled" },
  { value: "cancelled", label: "Cancel request" },
];

export default function HospitalRequestDetailPage() {
  const params = useParams();
  const requestId = params?.id;
  const { push } = useToast();
  const [request, setRequest] = useState(null);
  const [locationsData, setLocationsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [donationModal, setDonationModal] = useState(null);
  const [donationForm, setDonationForm] = useState({
    units: 1,
    donation_date: new Date().toISOString().slice(0, 10),
    notes: "",
    verify_now: true,
  });

  const load = useCallback(() => {
    if (!requestId) return;
    api(`/hospital/requests/${requestId}`)
      .then(setRequest)
      .catch((error) => push(error.message, "error"))
      .finally(() => setLoading(false));
  }, [requestId, push]);

  const loadLocations = useCallback(() => {
    if (!requestId) return;
    api(`/hospital/requests/${requestId}/donor-locations`)
      .then(setLocationsData)
      .catch(() => {});
  }, [requestId]);

  useEffect(() => {
    load();
    loadLocations();
  }, [load, loadLocations]);

  useEffect(() => {
    if (!request || ["fulfilled", "cancelled"].includes(request.status)) return;
    const timer = setInterval(loadLocations, 6000);
    return () => clearInterval(timer);
  }, [request, loadLocations]);

  async function updateStatus(nextStatus) {
    setBusy(true);
    try {
      const updated = await api(`/hospital/requests/${request.id}/status`, {
        method: "PATCH",
        body: { status: nextStatus },
      });
      setRequest(updated);
      loadLocations();
      push(`Request marked ${nextStatus.replaceAll("_", " ")}`, "success");
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function updateResponse(responseId, status) {
    setBusy(true);
    try {
      const updated = await api(`/hospital/requests/${request.id}/responses/${responseId}`, {
        method: "PATCH",
        body: { status },
      });
      setRequest(updated);
      push(`Donor marked ${status.replaceAll("_", " ")}`, "success");
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function submitDonation(event) {
    event.preventDefault();
    if (!donationModal) return;
    setBusy(true);
    try {
      await api("/hospital/donations", {
        method: "POST",
        body: {
          donor_id: donationModal.donor_id,
          request_id: request.id,
          units: Number(donationForm.units),
          donation_date: donationForm.donation_date,
          notes: donationForm.notes.trim() || null,
          verify_now: donationForm.verify_now,
        },
      });
      push("Donation recorded", "success");
      setDonationModal(null);
      load();
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <PageSkeletons />;
  if (!request) return null;

  const sharingDonors = locationsData?.donors || [];
  const donorStatuses = locationsData?.donor_statuses || [];
  const nonSharingDonors = donorStatuses.filter((d) => d.sharing_status !== "sharing");
  const statusByDonorId = Object.fromEntries(donorStatuses.map((d) => [d.donor_id, d.sharing_status]));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <Link href="/hospital/requests" className="text-sm font-semibold text-[#DC2626] hover:underline">
            ← Back to requests
          </Link>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[#0F172A]">{request.title}</h1>
          <p className="mt-1 text-sm text-slate-500">
            {request.blood_group} · {request.units} units · {request.city}{request.area ? ` (${request.area})` : ""} · {formatWhen(request.created_at)}
          </p>
        </div>
        <div className="flex gap-2">
          <StatusBadge value={request.urgency} />
          <StatusBadge value={request.status} />
        </div>
      </div>

      <Card className="p-6 space-y-4">
        <p className="text-sm leading-6 text-slate-700">{request.description}</p>
        {request.contact_info ? (
          <p className="text-sm text-slate-600"><span className="font-semibold">Contact:</span> {request.contact_info}</p>
        ) : null}
        <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-4">
          {STATUS_ACTIONS.map((action) => (
            <Button
              key={action.value}
              variant={action.value === "fulfilled" ? "success" : "secondary"}
              disabled={busy || request.status === action.value}
              onClick={() => updateStatus(action.value)}
            >
              {action.label}
            </Button>
          ))}
        </div>
      </Card>

      <Card className="p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-[#0F172A]">Donor locations</h2>
            <p className="mt-1 text-xs text-slate-500">
              Live location is shared only with the requesting hospital, only while the request is active, and the donor can stop anytime.
            </p>
          </div>
          {sharingDonors.length > 0 ? (
            <span className="rounded-full bg-green-50 px-3 py-1 text-xs font-semibold text-[#16A34A]">
              {sharingDonors.length} donor{sharingDonors.length === 1 ? "" : "s"} sharing
            </span>
          ) : null}
        </div>

        {sharingDonors.length === 0 ? (
          <EmptyState
            title="No donors are sharing live location"
            body="When an accepted donor consents to share their location while this request is active, they will appear on the map and list here."
          />
        ) : (
          <div className="space-y-4">
            <DonorLocationsMap hospital={locationsData.hospital} donors={sharingDonors} />
            <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-slate-50/50">
              {sharingDonors.map((d) => (
                <li key={d.donor_id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-sm">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-semibold text-[#0F172A]">{d.display_name}</p>
                      {d.arrived_nearby ? (
                        <span className="rounded-full bg-green-100 px-2.5 py-0.5 text-xs font-semibold text-[#16A34A]">
                          Arrived nearby
                        </span>
                      ) : null}
                    </div>
                    <p className="text-xs text-slate-500">
                      {d.blood_group} · {formatSecondsAgo(d.updated_at)}
                    </p>
                  </div>
                  <div className="text-right text-xs">
                    {d.distance_km != null ? (
                      <p className="font-semibold text-[#0F172A]">
                        {d.distance_km} km · ~{d.eta_minutes} min ETA
                      </p>
                    ) : (
                      <p className="text-slate-500">Set hospital coordinates for ETA</p>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}

        {nonSharingDonors.length > 0 ? (
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Accepted donors not sharing location
            </p>
            <ul className="mt-2 divide-y divide-slate-100">
              {nonSharingDonors.map((d) => (
                <li key={d.donor_id} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <span className="font-medium text-slate-800">
                    {d.display_name} <span className="text-xs text-slate-500">({d.blood_group})</span>
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                      d.sharing_status === "stopped_sharing"
                        ? "bg-amber-50 text-amber-800"
                        : "bg-slate-100 text-slate-600"
                    }`}
                  >
                    {d.sharing_status === "stopped_sharing" ? "Stopped sharing" : "Not sharing"}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </Card>

      <Card className="p-6">
        <RequestTimeline
          status={request.status}
          events={request.events}
          escalationLevel={request.escalation_level || 0}
        />
      </Card>

      <Card className="p-6">
        <h2 className="text-lg font-semibold text-[#0F172A]">Donor responses ({request.responses.length})</h2>
        <p className="mt-1 text-sm text-slate-500">
          Confirm a donation only after actual clinical completion. Accepting a request does not count as a donation.
        </p>
        {request.responses.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500">No donor responses yet.</p>
        ) : (
          <ul className="mt-4 space-y-3">
            {request.responses.map((resp) => (
              <li key={resp.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-slate-50 p-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-semibold text-[#0F172A]">{resp.display_name}</p>
                    {resp.reliability_badge ? (
                      <span className="rounded-full bg-green-50 px-2 py-0.5 text-xs font-semibold text-[#16A34A]">
                        {resp.reliability_badge}
                      </span>
                    ) : null}
                  </div>
                  <p className="text-sm text-slate-500">
                    {resp.blood_group} · {resp.area} · {formatWhen(resp.created_at)}
                  </p>
                  {resp.recently_donated && resp.eligibility_reminder ? (
                    <p className="mt-1 text-xs font-medium text-amber-800">
                      {resp.eligibility_reminder} ({resp.days_since_last_verified_donation} day(s) ago)
                    </p>
                  ) : null}
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge value={resp.status} />
                  {statusByDonorId[resp.donor_id] === "stopped_sharing" ? (
                    <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                      Stopped sharing
                    </span>
                  ) : statusByDonorId[resp.donor_id] === "not_sharing" ? (
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-600">
                      Not sharing
                    </span>
                  ) : null}
                  {resp.status === "accepted" ? (
                    <Button variant="secondary" disabled={busy} onClick={() => updateResponse(resp.id, "contacted")}>
                      Mark contacted
                    </Button>
                  ) : null}
                  {resp.status !== "declined" && resp.status !== "donation_confirmed" ? (
                    <Button
                      variant="success"
                      disabled={busy}
                      onClick={() => setDonationModal({ donor_id: resp.donor_id, display_name: resp.display_name })}
                    >
                      Confirm donation
                    </Button>
                  ) : null}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Modal
        open={Boolean(donationModal)}
        title={`Confirm donation for ${donationModal?.display_name || "donor"}`}
        onClose={() => setDonationModal(null)}
      >
        <form onSubmit={submitDonation} className="space-y-4">
          <Field label="Units donated">
            <input
              type="number"
              min={1}
              max={10}
              required
              className={inputClass}
              value={donationForm.units}
              onChange={(e) => setDonationForm((c) => ({ ...c, units: e.target.value }))}
            />
          </Field>
          <Field label="Donation date">
            <input
              type="date"
              required
              className={inputClass}
              value={donationForm.donation_date}
              onChange={(e) => setDonationForm((c) => ({ ...c, donation_date: e.target.value }))}
            />
          </Field>
          <Field label="Notes (optional)">
            <textarea
              className={inputClass}
              value={donationForm.notes}
              onChange={(e) => setDonationForm((c) => ({ ...c, notes: e.target.value }))}
            />
          </Field>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={donationForm.verify_now}
              onChange={(e) => setDonationForm((c) => ({ ...c, verify_now: e.target.checked }))}
            />
            Verify immediately and issue digital certificate
          </label>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setDonationModal(null)}>Cancel</Button>
            <Button type="submit" variant="success" disabled={busy}>
              {busy ? "Saving..." : "Record donation"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
