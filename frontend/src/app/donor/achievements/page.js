"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { formatDate } from "@/utils/constants";
import { Card, PageSkeletons, StatusBadge } from "@/components/ui";

export default function DonorAchievementsPage() {
  const { push } = useToast();
  const [data, setData] = useState(null);

  useEffect(() => {
    api("/donor/achievements")
      .then(setData)
      .catch((error) => push(error.message, "error"));
  }, [push]);

  if (!data) return <PageSkeletons />;

  const nextTarget = data.next_milestone || 50;
  const progress = Math.min(100, Math.round((data.verified_donations_count / nextTarget) * 100));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Achievements</h1>
        <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-600">
          Milestones celebrate verified contributions. Always follow medical guidance and safe donation intervals before donating.
        </p>
      </div>

      <Card className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm text-slate-500">Verified donations completed</p>
            <p className="mt-1 text-3xl font-semibold text-[#0F172A]">{data.verified_donations_count}</p>
          </div>
          <div className="text-right">
            <p className="text-sm text-slate-500">Milestones unlocked</p>
            <p className="mt-1 text-2xl font-semibold text-[#DC2626]">{data.unlocked_count} / {data.total_count}</p>
          </div>
        </div>
        <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-slate-100">
          <div className="h-full rounded-full bg-[#16A34A]" style={{ width: `${progress}%` }} />
        </div>
        <p className="mt-2 text-xs text-slate-500">
          {data.next_milestone
            ? `Next milestone at ${data.next_milestone} verified donation(s).`
            : "All current milestones unlocked."}
        </p>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data.achievements.map((item) => (
          <Card key={item.id} className={`p-5 ${item.unlocked ? "border-green-200 bg-green-50/20" : "opacity-80"}`}>
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                  {item.milestone_donations} verified donation{item.milestone_donations === 1 ? "" : "s"}
                </p>
                <h2 className="mt-1 text-lg font-semibold text-[#0F172A]">{item.title}</h2>
              </div>
              <StatusBadge value={item.unlocked ? "verified" : "pending"} />
            </div>
            <p className="mt-2 text-sm leading-6 text-slate-600">{item.description}</p>
            <p className="mt-3 text-xs text-slate-500">
              {item.unlocked ? `Unlocked ${formatDate(item.unlocked_at)}` : "Locked"}
            </p>
          </Card>
        ))}
      </div>
    </div>
  );
}
