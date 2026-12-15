"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatWhen } from "@/utils/constants";
import { Card, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";

export default function DonorResponsesPage() {
  const { push } = useToast();
  const [items, setItems] = useState(null);

  useEffect(() => {
    api("/donor/responses")
      .then(setItems)
      .catch((error) => push(error.message, "error"));
  }, [push]);

  if (!items) return <PageSkeletons />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">My request responses</h1>
        <p className="mt-1 text-sm text-slate-600">
          Track all emergency requests you responded to. Accepted responses do not count as verified donations until confirmed by a hospital or admin.
        </p>
      </div>
      {items.length === 0 ? (
        <EmptyState title="No responses yet" body="When you accept or decline an emergency request, it will appear here." />
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <Card key={item.id} className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <Link href={`/donor/requests/${item.request_id}`} className="font-semibold text-[#0F172A] hover:text-[#DC2626]">
                    {item.request_title}
                  </Link>
                  <p className="mt-1 text-sm text-slate-500">
                    {item.hospital_name} · {item.blood_group} · {item.units} units · {item.city} · {formatWhen(item.responded_at)}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <StatusBadge value={item.urgency} />
                  <StatusBadge value={item.request_status} />
                  <StatusBadge value={item.response_status} />
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
