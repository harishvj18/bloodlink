"use client";

import { useCallback, useEffect, useState } from "react";
import { api, withQuery } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatWhen } from "@/utils/constants";
import { Button, Card, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";

export default function AdminOutboxPage() {
  const { push } = useToast();
  const [items, setItems] = useState(null);
  const [channel, setChannel] = useState("");

  const load = useCallback(() => {
    api(withQuery("/admin/outbox", { channel }))
      .then(setItems)
      .catch((error) => push(error.message, "error"));
  }, [channel, push]);

  useEffect(() => {
    load();
  }, [load]);

  if (!items) return <PageSkeletons />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Alert outbox</h1>
          <p className="mt-1 text-sm text-slate-600">
            Outgoing email, SMS and WhatsApp alerts for opted-in donors. When provider keys are unset, alerts run in Demo mode and are stored here.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {["", "email", "sms", "whatsapp"].map((ch) => (
            <Button key={ch || "all"} variant={channel === ch ? "navy" : "secondary"} onClick={() => setChannel(ch)}>
              <span className="capitalize">{ch || "All"}</span>
            </Button>
          ))}
        </div>
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="Outbox is empty"
          body="When donors opt in to email, SMS or WhatsApp alerts and a matching emergency request is created, outgoing messages appear here."
        />
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <Card key={item.id} className="p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold uppercase text-slate-700">
                      {item.channel}
                    </span>
                    <span className="font-semibold text-[#0F172A]">{item.subject}</span>
                    {item.is_demo ? (
                      <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                        Demo mode
                      </span>
                    ) : null}
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Donor: {item.donor_name} {item.request_id ? `· Request #${item.request_id}` : ""} · {formatWhen(item.created_at)}
                  </p>
                  <p className="mt-2 rounded-xl bg-slate-50 p-3 text-sm text-slate-700">{item.body}</p>
                </div>
                <StatusBadge value={item.status === "demo" ? "pending" : item.status === "sent" ? "verified" : "rejected"} />
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
