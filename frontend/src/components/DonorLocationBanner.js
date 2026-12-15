"use client";

import Link from "next/link";
import { useDonorLocation } from "@/context/LocationShareContext";
import { Button } from "@/components/ui";

export default function DonorLocationBanner({ requestId = null }) {
  const {
    session,
    secondsSinceSent,
    accuracyWarning,
    reconnecting,
    stopSharing,
  } = useDonorLocation();

  if (!session) return null;
  if (requestId && Number(requestId) !== Number(session.requestId)) return null;

  return (
    <div className="sticky top-3 z-30 rounded-2xl border border-green-300 bg-green-50/95 px-4 py-3 shadow-md backdrop-blur">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-start gap-2.5">
          <span className="mt-1.5 h-2.5 w-2.5 shrink-0 animate-pulse rounded-full bg-[#16A34A]" />
          <div>
            <p className="text-sm font-semibold text-[#0F172A]">
              Sharing live location with {session.hospitalName}
            </p>
            <p className="text-xs text-slate-600">
              {reconnecting
                ? "Reconnecting — waiting for internet connection to resume updates..."
                : secondsSinceSent !== null
                  ? `last sent ${secondsSinceSent} second${secondsSinceSent === 1 ? "" : "s"} ago`
                  : "Acquiring GPS fix..."}
              {" · "}
              Updates continue while open; location updates may pause when the page is closed.
            </p>
            {accuracyWarning ? (
              <p className="mt-1 text-xs font-medium text-amber-800">{accuracyWarning}</p>
            ) : null}
          </div>
        </div>
        <div className="flex items-center gap-2">
          {!requestId ? (
            <Link
              href={`/donor/requests/${session.requestId}`}
              className="rounded-xl border border-green-300 bg-white px-3 py-1.5 text-xs font-semibold text-[#16A34A] hover:bg-green-100"
            >
              Open request
            </Link>
          ) : null}
          <Button variant="secondary" className="px-3 py-1.5 text-xs" onClick={() => stopSharing(session.requestId)}>
            Stop sharing
          </Button>
        </div>
      </div>
    </div>
  );
}
