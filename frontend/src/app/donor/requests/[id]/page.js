"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/services/api";
import { clientDistanceMeters, useDonorLocation } from "@/context/LocationShareContext";
import { useToast } from "@/context/ToastContext";
import { formatWhen } from "@/utils/constants";
import AcceptRequestDialog from "@/components/AcceptRequestDialog";
import DonorLocationBanner from "@/components/DonorLocationBanner";
import RequestTimeline from "@/components/RequestTimeline";
import { Button, Card, ConfirmDialog, PageSkeletons, StatusBadge } from "@/components/ui";

const DonorRouteMap = dynamic(() => import("@/components/DonorRouteMap"), {
  ssr: false,
  loading: () => <div className="h-72 w-full animate-pulse rounded-2xl bg-slate-200/80" />,
});

const DEMO_MODE_ENABLED = process.env.NEXT_PUBLIC_DEMO_MODE === "true";

export default function DonorRequestDetailPage() {
  const params = useParams();
  const requestId = params?.id;
  const { push } = useToast();
  const {
    session,
    liveCoords,
    setLiveCoords,
    secondsSinceSent,
    locationError,
    accuracyWarning,
    reconnecting,
    tabHidden,
    startSharing,
    stopSharing,
    stopLocally,
    syncWithRequests,
    sendLocationFix,
  } = useDonorLocation();

  const [request, setRequest] = useState(null);
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);

  const [simulating, setSimulating] = useState(false);
  const simTimerRef = useRef(null);

  const load = useCallback(() => {
    if (!requestId) return;
    api(`/donor/requests/${requestId}`)
      .then((data) => {
        setRequest(data);
        syncWithRequests([data]);
      })
      .catch((error) => push(error.message, "error"))
      .finally(() => setLoading(false));
  }, [requestId, push, syncWithRequests]);

  useEffect(() => {
    load();
  }, [load]);

  const stopSimulation = useCallback(() => {
    if (simTimerRef.current !== null) {
      clearInterval(simTimerRef.current);
      simTimerRef.current = null;
    }
    setSimulating(false);
  }, []);

  useEffect(() => {
    return () => stopSimulation();
  }, [stopSimulation]);

  const isSharingThisRequest = Boolean(session && Number(session.requestId) === Number(requestId));

  // Poll request status periodically while sharing so fulfil/cancel/donation completed stops automatically
  useEffect(() => {
    if (!isSharingThisRequest) return;
    const timer = setInterval(load, 10000);
    return () => clearInterval(timer);
  }, [isSharingThisRequest, load]);

  async function submitDecision(statusValue, shareLocation = false) {
    if (!request) return;
    setBusy(true);
    try {
      const updated = await api(`/donor/requests/${request.id}/respond`, {
        method: "POST",
        body: { status: statusValue, share_location: shareLocation },
      });
      setRequest(updated);
      if (statusValue === "accepted" && shareLocation) {
        startSharing(request.id, request.hospital_name);
      } else if (isSharingThisRequest || statusValue === "declined") {
        stopSimulation();
        await stopSharing(request.id);
      }
      push(`Response recorded as ${statusValue}`, "success");
      setPending(null);
      load();
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  function startDemoSimulation() {
    if (!request || request.hospital_lat == null || request.hospital_lng == null) {
      push("Hospital coordinates are required to simulate movement.", "error");
      return;
    }
    stopSimulation();
    setSimulating(true);
    const targetLat = request.hospital_lat;
    const targetLng = request.hospital_lng;
    const activeDonorLat = liveCoords?.latitude ?? request.donor_last_lat;
    const activeDonorLng = liveCoords?.longitude ?? request.donor_last_lng;

    const startLat = activeDonorLat != null ? activeDonorLat : targetLat - 0.012;
    const startLng = activeDonorLng != null ? activeDonorLng : targetLng - 0.012;
    const totalSteps = 8;
    let step = 0;

    push("Demo mode: simulating movement toward hospital every 2 seconds", "info");

    const emitStep = async () => {
      step += 1;
      const ratio = Math.min(1, step / totalSteps);
      const nextCoords = {
        latitude: Number((startLat + (targetLat - startLat) * ratio).toFixed(6)),
        longitude: Number((startLng + (targetLng - startLng) * ratio).toFixed(6)),
        accuracy: 15,
      };
      setLiveCoords(nextCoords);
      await sendLocationFix(request.id, nextCoords, { force: true });
      if (step >= totalSteps) {
        stopSimulation();
        load();
      }
    };

    emitStep();
    simTimerRef.current = setInterval(emitStep, 2000);
  }

  if (loading) return <PageSkeletons />;
  if (!request) return null;

  const canRespond = !["fulfilled", "cancelled"].includes(request.status);
  const canShareLocation =
    canRespond && (request.my_response === "accepted" || request.my_response === "contacted");
  const showWhereToGo =
    canRespond && request.my_response !== "declined" && request.my_response !== "donation_confirmed";

  const donorLat = isSharingThisRequest && liveCoords
    ? liveCoords.latitude
    : request.donor_last_lat;
  const donorLng = isSharingThisRequest && liveCoords
    ? liveCoords.longitude
    : request.donor_last_lng;

  const liveDistMeters = clientDistanceMeters(
    donorLat,
    donorLng,
    request.hospital_lat,
    request.hospital_lng
  );
  const displayDistKm =
    liveDistMeters != null ? Number((liveDistMeters / 1000).toFixed(1)) : request.distance_km;
  const displayEtaMin =
    displayDistKm != null ? Math.max(1, Math.round((displayDistKm / 30) * 60)) : null;

  const mapsUrl =
    request.hospital_lat != null && request.hospital_lng != null
      ? `https://www.google.com/maps/dir/?api=1&destination=${request.hospital_lat},${request.hospital_lng}`
      : `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(
          [request.hospital_name, request.hospital_address, request.hospital_city || request.city]
            .filter(Boolean)
            .join(", ")
        )}`;

  return (
    <div className="space-y-6">
      <DonorLocationBanner requestId={request.id} />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link href="/donor/requests" className="text-sm font-semibold text-[#DC2626] hover:underline">
            ← Back to requests
          </Link>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[#0F172A]">{request.title}</h1>
          <p className="mt-1 text-sm text-slate-500">
            {request.hospital_name} · {request.city}{request.area ? ` (${request.area})` : ""} · {formatWhen(request.created_at)}
          </p>
        </div>
        <div className="flex gap-2">
          <StatusBadge value={request.urgency} />
          <StatusBadge value={request.status} />
        </div>
      </div>

      <Card className="p-6 space-y-4">
        <div className="grid gap-4 sm:grid-cols-3 text-sm">
          <div>
            <p className="text-slate-500">Blood group</p>
            <p className="mt-1 font-semibold text-[#DC2626]">{request.blood_group}</p>
          </div>
          <div>
            <p className="text-slate-500">Units requested</p>
            <p className="mt-1 font-semibold text-[#0F172A]">{request.units}</p>
          </div>
          <div>
            <p className="text-slate-500">Your status</p>
            <div className="mt-1">
              {request.my_response ? <StatusBadge value={request.my_response} /> : <span className="text-slate-500">Not responded</span>}
            </div>
          </div>
        </div>
        {request.donor_recently_donated && request.donor_eligibility_reminder ? (
          <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs font-medium text-amber-950">
            {request.donor_eligibility_reminder} ({request.donor_days_since_last_verified_donation} day(s) since last verified donation). Eligibility is decided by healthcare professionals.
          </div>
        ) : null}
        <p className="text-sm leading-6 text-slate-700">{request.description}</p>
        {request.contact_info ? (
          <p className="rounded-xl bg-slate-50 px-3 py-2 text-sm text-slate-700">
            <span className="font-semibold">Hospital coordination contact:</span> {request.contact_info}
          </p>
        ) : null}
        {canRespond ? (
          <div className="flex flex-wrap gap-2 pt-2">
            <Button variant="success" onClick={() => setPending("accepted")}>Accept</Button>
            <Button variant="secondary" onClick={() => setPending("declined")}>Decline</Button>
          </div>
        ) : null}
      </Card>

      {showWhereToGo ? (
        <Card className="p-6 space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold text-[#0F172A]">Where to go</h2>
              <p className="mt-1 text-sm font-medium text-slate-800">{request.hospital_name}</p>
              <p className="text-sm text-slate-600">
                {[request.hospital_address, request.hospital_city || request.city].filter(Boolean).join(", ")}
              </p>
              {displayDistKm != null ? (
                <p className="mt-1 text-xs font-semibold text-[#16A34A]">
                  {liveDistMeters != null && liveDistMeters < 100
                    ? "Arrived nearby (<100 m)"
                    : `${displayDistKm} km away · ~${displayEtaMin} min ETA`}
                </p>
              ) : null}
            </div>
            <a
              href={mapsUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-center rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-[#0F172A] shadow-sm transition hover:bg-slate-50"
            >
              Open in Google Maps
            </a>
          </div>

          {request.hospital_lat != null && request.hospital_lng != null ? (
            <DonorRouteMap
              hospital={{
                name: request.hospital_name,
                address: [request.hospital_address, request.hospital_city || request.city].filter(Boolean).join(", "),
                lat: request.hospital_lat,
                lng: request.hospital_lng,
              }}
              donor={donorLat != null && donorLng != null ? { lat: donorLat, lng: donorLng } : null}
            />
          ) : (
            <p className="rounded-xl border border-dashed border-slate-200 px-4 py-3 text-xs text-slate-500">
              Map coordinates for this hospital are not available yet. Use &ldquo;Open in Google Maps&rdquo; above for directions.
            </p>
          )}
        </Card>
      ) : null}

      {canShareLocation ? (
        <Card className="p-6 space-y-3 border-green-200 bg-green-50/20">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-[#0F172A]">
                Share your live location with {request.hospital_name}
              </h2>
              <p className="mt-1 text-xs leading-5 text-slate-600">
                Live location is shared only with the requesting hospital, only while the request is active, and the donor can stop anytime.
              </p>
            </div>
            {isSharingThisRequest ? (
              <span className="inline-flex items-center gap-2 rounded-full bg-green-100 px-3 py-1 text-xs font-semibold text-[#16A34A]">
                <span className="h-2 w-2 animate-pulse rounded-full bg-[#16A34A]" />
                Sharing location
              </span>
            ) : null}
          </div>

          {locationError ? (
            <p className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              {locationError}
            </p>
          ) : null}

          {accuracyWarning ? (
            <p className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              {accuracyWarning}
            </p>
          ) : null}

          {reconnecting ? (
            <p className="rounded-xl border border-sky-200 bg-sky-50 px-3 py-2 text-xs font-medium text-sky-900">
              Reconnecting — updates will resume automatically when your connection returns.
            </p>
          ) : null}

          <div className="flex flex-wrap items-center gap-3">
            {!isSharingThisRequest ? (
              <Button variant="success" onClick={() => startSharing(request.id, request.hospital_name)}>
                Share live location
              </Button>
            ) : (
              <>
                <Button
                  variant="secondary"
                  onClick={() => {
                    stopSimulation();
                    stopSharing(request.id);
                  }}
                >
                  Stop sharing
                </Button>
                <span className="text-xs text-slate-600">
                  {secondsSinceSent !== null
                    ? `last sent ${secondsSinceSent} second${secondsSinceSent === 1 ? "" : "s"} ago`
                    : "Acquiring GPS fix..."}
                </span>
              </>
            )}

            {DEMO_MODE_ENABLED && request.hospital_lat != null && request.hospital_lng != null ? (
              !simulating ? (
                <Button variant="navy" onClick={startDemoSimulation}>
                  Simulate movement (Demo mode)
                </Button>
              ) : (
                <Button variant="secondary" onClick={stopSimulation}>
                  Stop simulation (Demo mode)
                </Button>
              )
            ) : null}
          </div>

          <p className="text-xs text-slate-500">
            {tabHidden
              ? "Tab hidden — keeping updates active while permitted; location updates may pause if the page is closed."
              : "Location updates send every 10 seconds or when you move more than ~20 m, and may pause when the page is closed."}
          </p>
        </Card>
      ) : (
        <p className="text-xs text-slate-500">
          Live location is shared only with the requesting hospital, only while the request is active, and the donor can stop anytime.
        </p>
      )}

      <Card className="p-6">
        <RequestTimeline
          status={request.status}
          events={request.events}
          escalationLevel={request.escalation_level || 0}
        />
      </Card>

      <AcceptRequestDialog
        open={pending === "accepted"}
        hospitalName={request.hospital_name}
        onAcceptAndShare={() => submitDecision("accepted", true)}
        onAcceptOnly={() => submitDecision("accepted", false)}
        onClose={() => setPending(null)}
        busy={busy}
      />
      <ConfirmDialog
        open={pending === "declined"}
        title="Decline this request?"
        body="This records your response and stops any active location sharing for this request. Medical eligibility is verified by healthcare staff."
        confirmLabel="Decline"
        onConfirm={() => {
          stopLocally(request.id);
          submitDecision("declined", false);
        }}
        onClose={() => setPending(null)}
        busy={busy}
      />
    </div>
  );
}
