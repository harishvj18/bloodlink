"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useI18n } from "@/context/I18nContext";
import { useToast } from "@/context/ToastContext";
import { blockedMessage, formatWhen } from "@/utils/constants";
import { Button, Card, PageSkeletons, StatusBadge } from "@/components/ui";

export default function HospitalDashboard() {
  const { t, translateNotification } = useI18n();
  const { push } = useToast();
  const [profile, setProfile] = useState(null);
  const [requests, setRequests] = useState([]);
  const [donations, setDonations] = useState([]);
  const [notifications, setNotifications] = useState({ unread_count: 0, items: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api("/hospital/profile"),
      api("/hospital/requests"),
      api("/hospital/donations"),
      api("/notifications"),
    ])
      .then(([nextProfile, nextRequests, nextDonations, nextNotifs]) => {
        setProfile(nextProfile);
        setRequests(nextRequests);
        setDonations(nextDonations);
        setNotifications(nextNotifs);
      })
      .catch((error) => push(error.message, "error"))
      .finally(() => setLoading(false));
  }, [push]);

  if (loading) return <PageSkeletons />;
  if (!profile) return null;

  const verified = profile.verification_status === "verified";
  const active = requests.filter((item) => ["open", "responses_received"].includes(item.status)).length;
  const inProgress = requests.filter((item) => item.status === "in_progress").length;
  const fulfilled = requests.filter((item) => item.status === "fulfilled").length;
  const responses = requests.reduce((sum, item) => sum + item.response_count, 0);
  const verifiedDonations = donations.filter((item) => item.verification_status === "verified").length;
  const demo = profile.email.endsWith("@bloodlink.demo");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-slate-500">{t("hospitalDash.label")}</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-[#0F172A]">{profile.hospital_name}</h1>
          {demo ? <p className="mt-1 text-xs font-medium text-slate-400">{t("common.demoAccount")}</p> : null}
        </div>
        <div className="flex flex-wrap gap-3">
          {verified ? (
            <>
              <Link href="/hospital/search"><Button>{t("hospitalDash.searchDonors")}</Button></Link>
              <Link href="/hospital/requests/new"><Button variant="navy">{t("hospitalDash.createRequest")}</Button></Link>
            </>
          ) : (
            <Link href="/hospital/verification"><Button>{t("hospitalDash.seeVerification")}</Button></Link>
          )}
        </div>
      </div>

      {!verified ? (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-950">
          {blockedMessage(profile.verification_status)}
        </div>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Card className="p-5">
          <p className="text-sm text-slate-500">{t("hospitalDash.verification")}</p>
          <div className="mt-3">
            <StatusBadge value={profile.verification_status} />
          </div>
          <Link href="/hospital/verification" className="mt-4 inline-block text-sm font-semibold text-[#DC2626]">
            {t("hospitalDash.viewStatus")}
          </Link>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-slate-500">{t("hospitalDash.openRequests")}</p>
          <p className="mt-2 text-3xl font-semibold text-[#0F172A]">{active}</p>
          <p className="mt-1 text-xs text-slate-500">{requests.length}</p>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-slate-500">{t("hospitalDash.inProgress")}</p>
          <p className="mt-2 text-3xl font-semibold text-[#0F172A]">{inProgress}</p>
          <p className="mt-1 text-xs text-slate-500">{fulfilled} fulfilled</p>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-slate-500">{t("hospitalDash.donorResponses")}</p>
          <p className="mt-2 text-3xl font-semibold text-[#0F172A]">{responses}</p>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-slate-500">{t("hospitalDash.verifiedDonations")}</p>
          <p className="mt-2 text-3xl font-semibold text-[#0F172A]">{verifiedDonations}</p>
          <Link href="/hospital/donations" className="mt-2 inline-block text-xs font-semibold text-[#DC2626]">
            {t("hospitalDash.manageRecords")}
          </Link>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-[#0F172A]">{t("hospitalDash.recentRequests")}</h2>
            <Link href="/hospital/requests" className="text-sm font-semibold text-[#DC2626]">{t("hospitalDash.manageAll")}</Link>
          </div>
          {requests.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">No emergency requests posted yet.</p>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100">
              {requests.slice(0, 4).map((req) => (
                <li key={req.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                  <div>
                    <Link href={`/hospital/requests/${req.id}`} className="font-medium text-slate-900 hover:text-[#DC2626]">
                      {req.title}
                    </Link>
                    <p className="text-xs text-slate-500">
                      {req.blood_group} · {req.units} units · {req.response_count} response(s) · {formatWhen(req.created_at)}
                    </p>
                  </div>
                  <StatusBadge value={req.status} />
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-[#0F172A]">{t("nav.notifications")} ({notifications.unread_count})</h2>
            <Link href="/hospital/notifications" className="text-sm font-semibold text-[#DC2626]">{t("common.viewAll")}</Link>
          </div>
          {notifications.items.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">{t("notifUI.emptyAll")}</p>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100">
              {notifications.items.slice(0, 4).map((item) => {
                const localized = translateNotification(item);
                return (
                  <li key={item.id} className="py-2.5 text-sm">
                    <p className="font-medium text-slate-900">{localized.title}</p>
                    <p className="text-xs text-slate-500">{localized.message}</p>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
