"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/services/api";
import { useToast } from "@/context/ToastContext";
import { Button, Card, EmptyState, Field, PageSkeletons, inputClass } from "@/components/ui";

const AnalyticsHeatmap = dynamic(() => import("@/components/AnalyticsHeatmap"), {
  ssr: false,
  loading: () => <div className="h-80 w-full animate-pulse rounded-2xl bg-slate-200/80" />,
});

const DONUT_COLORS = ["#DC2626", "#0F172A", "#16A34A", "#F59E0B", "#64748B", "#0284C7"];

function formatDuration(minutes) {
  if (minutes == null) return "N/A";
  if (minutes < 60) return `${minutes} min`;
  const hrs = (minutes / 60).toFixed(1);
  return `${hrs} hr`;
}

export default function AdminAnalyticsPage() {
  const { push } = useToast();
  const [data, setData] = useState(null);
  const [announcement, setAnnouncement] = useState({ title: "", message: "", target_role: "all" });
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/admin/analytics")
      .then(setData)
      .catch((error) => push(error.message, "error"));
  }, [push]);

  async function sendAnnouncement(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const res = await api("/admin/announcements", {
        method: "POST",
        body: announcement,
      });
      setAnnouncement({ title: "", message: "", target_role: "all" });
      push(`Announcement sent to ${res.sent_to} user(s)`, "success");
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (!data) return <PageSkeletons />;

  const statusData = (data.request_status_distribution || []).map((item) => ({
    ...item,
    name: item.label.replaceAll("_", " "),
  }));

  const hospData = (data.hospital_verification_distribution || []).map((item) => ({
    ...item,
    name: item.label.replaceAll("_", " "),
  }));

  const dailyData = (data.requests_per_day || []).map((d) => ({
    ...d,
    shortDate: d.date.slice(5),
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Platform analytics</h1>
          <p className="mt-1 text-sm text-slate-600">All charts and metrics are aggregated directly from the database.</p>
        </div>
        {data.includes_demo_data ? (
          <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
            Includes seeded demo data
          </span>
        ) : null}
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="p-5">
          <p className="text-sm text-slate-500">Fulfilment rate</p>
          <p className="mt-2 text-3xl font-semibold text-[#16A34A]">{data.fulfilment_rate_percent}%</p>
          <p className="mt-1 text-xs text-slate-500">Fulfilled vs total emergency requests</p>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-slate-500">Avg time to first response</p>
          <p className="mt-2 text-3xl font-semibold text-[#0F172A]">
            {formatDuration(data.avg_time_to_first_response_minutes)}
          </p>
          <p className="mt-1 text-xs text-slate-500">Across requests with donor responses</p>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-slate-500">Avg time to fulfilment</p>
          <p className="mt-2 text-3xl font-semibold text-[#0F172A]">
            {formatDuration(data.avg_time_to_fulfilment_minutes)}
          </p>
          <p className="mt-1 text-xs text-slate-500">From creation to fulfilled status</p>
        </Card>
      </div>

      <Card className="p-6">
        <h2 className="text-lg font-semibold text-[#0F172A]">Requests per day (last 30 days)</h2>
        <div className="mt-4 h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={dailyData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="shortDate" tick={{ fontSize: 11, fill: "#64748B" }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748B" }} />
              <Tooltip />
              <Line type="monotone" dataKey="count" name="Requests" stroke="#DC2626" strokeWidth={2.5} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="p-6">
          <h2 className="text-lg font-semibold text-[#0F172A]">Requests by blood group</h2>
          {!data.requests_by_blood_group?.length ? (
            <p className="mt-4 text-sm text-slate-500">No emergency requests yet.</p>
          ) : (
            <div className="mt-4 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.requests_by_blood_group}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#334155" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748B" }} />
                  <Tooltip />
                  <Bar dataKey="count" name="Requests" fill="#DC2626" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-6">
          <h2 className="text-lg font-semibold text-[#0F172A]">Requests by city</h2>
          {!data.requests_by_city?.length ? (
            <p className="mt-4 text-sm text-slate-500">No emergency requests yet.</p>
          ) : (
            <div className="mt-4 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.requests_by_city}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#334155" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748B" }} />
                  <Tooltip />
                  <Bar dataKey="count" name="Requests" fill="#0F172A" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-6">
          <h2 className="text-lg font-semibold text-[#0F172A]">Request status distribution</h2>
          {!statusData.length ? (
            <p className="mt-4 text-sm text-slate-500">No requests yet.</p>
          ) : (
            <div className="mt-4 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={statusData} dataKey="count" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3}>
                    {statusData.map((_, idx) => (
                      <Cell key={idx} fill={DONUT_COLORS[idx % DONUT_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-6">
          <h2 className="text-lg font-semibold text-[#0F172A]">Donor blood group supply</h2>
          {!data.blood_group_distribution?.length ? (
            <p className="mt-4 text-sm text-slate-500">No donors yet.</p>
          ) : (
            <div className="mt-4 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.blood_group_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#334155" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748B" }} />
                  <Tooltip />
                  <Bar dataKey="count" name="Donors" fill="#16A34A" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>

      <Card className="p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-[#0F172A]">Emergency request heatmap</h2>
            <p className="text-sm text-slate-500">Circle size scales with request volume at each hospital location.</p>
          </div>
          {hospData.length ? (
            <span className="text-xs text-slate-500">
              {data.request_heatmap_points?.length || 0} location cluster(s)
            </span>
          ) : null}
        </div>
        {!data.request_heatmap_points?.length ? (
          <EmptyState
            title="No geocoded requests yet"
            body="Hospital coordinates on emergency requests appear here once hospitals save latitude and longitude."
          />
        ) : (
          <AnalyticsHeatmap points={data.request_heatmap_points} />
        )}
      </Card>

      <Card className="p-6">
        <h2 className="text-lg font-semibold text-[#0F172A]">Send platform announcement</h2>
        <p className="mt-1 text-sm text-slate-500">Deliver an official notification to donors, hospitals or everyone.</p>
        <form onSubmit={sendAnnouncement} className="mt-4 space-y-3 sm:max-w-lg">
          <Field label="Audience">
            <select
              className={inputClass}
              value={announcement.target_role}
              onChange={(e) => setAnnouncement((c) => ({ ...c, target_role: e.target.value }))}
            >
              <option value="all">All active users</option>
              <option value="donor">Donors only</option>
              <option value="hospital">Hospitals only</option>
            </select>
          </Field>
          <Field label="Title">
            <input
              className={inputClass}
              required
              minLength={3}
              value={announcement.title}
              onChange={(e) => setAnnouncement((c) => ({ ...c, title: e.target.value }))}
            />
          </Field>
          <Field label="Message">
            <textarea
              className={inputClass}
              required
              minLength={5}
              value={announcement.message}
              onChange={(e) => setAnnouncement((c) => ({ ...c, message: e.target.value }))}
            />
          </Field>
          <Button type="submit" disabled={busy}>{busy ? "Sending..." : "Broadcast announcement"}</Button>
        </form>
      </Card>
    </div>
  );
}
