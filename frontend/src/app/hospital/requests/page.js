"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatWhen } from "@/utils/constants";
import { Button, Card, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";

export default function HospitalRequestsPage() {
  const { push } = useToast();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    api("/hospital/requests")
      .then(setRequests)
      .catch((error) => push(error.message, "error"))
      .finally(() => setLoading(false));
  }, [push]);

  if (loading) return <PageSkeletons />;

  const filtered = requests.filter((req) => {
    if (filter === "active") return ["open", "responses_received", "in_progress"].includes(req.status);
    if (filter === "closed") return ["fulfilled", "cancelled"].includes(req.status);
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Requests</h1>
          <p className="mt-1 text-sm text-slate-600">
            Track request progress, update statuses, coordinate donor responses and confirm completed donations.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {[
            ["all", "All"],
            ["active", "Active"],
            ["closed", "History"],
          ].map(([key, label]) => (
            <Button key={key} variant={filter === key ? "navy" : "secondary"} onClick={() => setFilter(key)}>
              {label}
            </Button>
          ))}
          <Link href="/hospital/requests/new">
            <Button>New request</Button>
          </Link>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState title="No requests in this view" body="Verified hospitals can post an emergency request from New request." />
      ) : (
        <div className="space-y-4">
          {filtered.map((request) => (
            <Card key={request.id} className="p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <Link href={`/hospital/requests/${request.id}`} className="text-lg font-semibold text-[#0F172A] hover:text-[#DC2626]">
                    {request.title}
                  </Link>
                  <p className="mt-1 text-sm text-slate-500">
                    {request.blood_group} · {request.units} units · {request.city}{request.area ? ` (${request.area})` : ""} · {formatWhen(request.created_at)}
                  </p>
                </div>
                <div className="flex gap-2">
                  <StatusBadge value={request.urgency} />
                  <StatusBadge value={request.status} />
                </div>
              </div>
              <p className="mt-3 text-sm leading-6 text-slate-600">{request.description}</p>
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
                <p className="text-sm text-slate-600">
                  {request.response_count} total response(s) · {request.accepted_count} accepted/active
                </p>
                <Link href={`/hospital/requests/${request.id}`}>
                  <Button variant="secondary">Track & manage</Button>
                </Link>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
