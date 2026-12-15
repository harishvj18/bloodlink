"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { useI18n } from "@/context/I18nContext";
import { useDonorLocation } from "@/context/LocationShareContext";
import { useToast } from "@/context/ToastContext";
import DonorLocationBanner from "@/components/DonorLocationBanner";
import { Button, Card, EmptyState, PageSkeletons, StatusBadge } from "@/components/ui";
import { formatDate, formatWhen } from "@/utils/constants";

export default function DonorDashboard() {
  const { refresh } = useAuth();
  const { t, translateNotification } = useI18n();
  const { syncWithRequests } = useDonorLocation();
  const { push } = useToast();
  const [profile, setProfile] = useState(null);
  const [requests, setRequests] = useState([]);
  const [donations, setDonations] = useState([]);
  const [achievements, setAchievements] = useState(null);
  const [notifications, setNotifications] = useState({ unread_count: 0, items: [] });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      api("/donor/profile"),
      api("/donor/requests"),
      api("/donor/donations"),
      api("/donor/achievements"),
      api("/notifications"),
    ])
      .then(([nextProfile, nextRequests, nextDonations, nextAchievements, nextNotifs]) => {
        if (!active) return;
        setProfile(nextProfile);
        setRequests(nextRequests);
        syncWithRequests(nextRequests);
        setDonations(nextDonations);
        setAchievements(nextAchievements);
        setNotifications(nextNotifs);
      })
      .catch((error) => push(error.message, "error"))
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [push, syncWithRequests]);

  async function toggle() {
    if (!profile) return;
    setBusy(true);
    try {
      const next = await api("/donor/availability", {
        method: "PATCH",
        body: { available: !profile.available },
      });
      setProfile(next);
      await refresh();
      push(next.available ? "Marked available" : "Marked unavailable", "success");
    } catch (error) {
      push(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <PageSkeletons />;
  if (!profile) return <EmptyState title="Profile unavailable" body="Reload the page. If this continues, log in again." />;

  const demo = profile.email.endsWith("@bloodlink.demo");
  const unlockedBadges = (achievements?.achievements || []).filter((item) => item.unlocked);

  return (
    <div className="space-y-6">
      <DonorLocationBanner />
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-slate-500">{t("donorDash.label")}</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-[#0F172A]">
            {t("donorDash.welcome", { name: profile.name })}
          </h1>
          {demo ? <p className="mt-1 text-xs font-medium text-slate-400">{t("common.demoAccount")}</p> : null}
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href="/donor/requests"><Button variant="secondary">{t("donorDash.viewRequests")}</Button></Link>
          <Link href="/donor/certificates"><Button>{t("donorDash.certificates")}</Button></Link>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-5">
          <p className="text-sm text-slate-500">{t("donorDash.profileCompletion")}</p>
          <p className="mt-2 text-3xl font-semibold text-[#0F172A]">{profile.completion_percent}%</p>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-100">
            <div className="h-full rounded-full bg-[#DC2626]" style={{ width: `${profile.completion_percent}%` }} />
          </div>
          <Link href="/donor/profile" className="mt-3 inline-block text-sm font-semibold text-[#DC2626]">
            {t("donorDash.editProfile")}
          </Link>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-slate-500">{t("donorDash.bloodGroup")}</p>
          <p className="mt-2 text-3xl font-semibold text-[#0F172A]">{profile.blood_group}</p>
          <p className="mt-2 text-sm text-slate-500">{profile.area}, {profile.city}</p>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-slate-500">{t("donorDash.availability")}</p>
          <p className="mt-2 text-lg font-semibold text-[#0F172A]">
            {profile.available ? t("common.available") : t("common.unavailable")}
          </p>
          <button
            type="button"
            onClick={toggle}
            disabled={busy}
            className={`mt-4 inline-flex items-center rounded-full px-1 py-1 ${profile.available ? "bg-green-100" : "bg-slate-200"}`}
            aria-pressed={profile.available}
          >
            <span className={`h-6 w-11 rounded-full p-0.5 transition ${profile.available ? "bg-[#16A34A]" : "bg-slate-400"}`}>
              <span className={`block h-5 w-5 rounded-full bg-white transition ${profile.available ? "translate-x-5" : ""}`} />
            </span>
            <span className="px-3 text-sm font-medium text-slate-700">{busy ? "..." : profile.available ? "On" : "Off"}</span>
          </button>
        </Card>
        <Card className="p-5">
          <p className="text-sm text-slate-500">{t("donorDash.verifiedDonations")}</p>
          <p className="mt-2 text-3xl font-semibold text-[#0F172A]">{profile.verified_donations_count}</p>
          <p className="mt-1 text-xs text-slate-500">
            {t("donorDash.lastVerified")}: {formatDate(profile.last_verified_donation_date)}
          </p>
          <Link href="/donor/donations" className="mt-2 inline-block text-sm font-semibold text-[#DC2626]">
            {t("donorDash.history")}
          </Link>
        </Card>
      </div>

      <Card className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-sm text-slate-500">{t("donorDash.nextSuggested")}</p>
            <p className="mt-1 text-xl font-semibold text-[#0F172A]">
              {profile.next_suggested_date
                ? formatDate(profile.next_suggested_date)
                : t("donorDash.noVerifiedYet")}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {profile.days_since_last_verified_donation != null
                ? `${profile.days_since_last_verified_donation} / ${profile.cooldown_days} days. `
                : ""}
              {t("donorDash.eligibilityDisclaimer")}
            </p>
          </div>
            {profile.recently_donated && profile.eligibility_reminder ? (
              <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
                {profile.eligibility_reminder}
              </span>
            ) : null}
            {profile.reliability_badge ? (
              <Link
                href="/donor/profile#reliability"
                className="rounded-full bg-green-50 px-3 py-1 text-xs font-semibold text-[#16A34A]"
              >
                {profile.reliability_badge}
                {profile.reliability_score != null ? ` (${profile.reliability_score}%)` : ""}
              </Link>
            ) : null}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-[#0F172A]">{t("donorDash.recentRequests")}</h2>
            <Link href="/donor/requests" className="text-sm font-semibold text-[#DC2626]">{t("common.viewAll")}</Link>
          </div>
          {requests.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">{t("donorDash.noMatchingRequests")}</p>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100">
              {requests.slice(0, 3).map((request) => (
                <li key={request.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <div>
                    <Link href={`/donor/requests/${request.id}`} className="font-medium text-slate-900 hover:text-[#DC2626]">
                      {request.title}
                    </Link>
                    <p className="text-sm text-slate-500">{request.hospital_name} · {request.city} · {formatWhen(request.created_at)}</p>
                  </div>
                  <StatusBadge value={request.urgency} />
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-[#0F172A]">{t("donorDash.achievementsTitle")}</h2>
            <Link href="/donor/achievements" className="text-sm font-semibold text-[#DC2626]">{t("donorDash.allMilestones")}</Link>
          </div>
          <p className="mt-1 text-sm text-slate-500">
            {achievements?.unlocked_count || 0} of {achievements?.total_count || 5} milestones unlocked
            {achievements?.next_milestone ? ` · Next at ${achievements.next_milestone} verified donations` : ""}
          </p>
          {unlockedBadges.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">Complete your first verified donation to earn the First Saver badge.</p>
          ) : (
            <div className="mt-4 flex flex-wrap gap-2">
              {unlockedBadges.map((badge) => (
                <span key={badge.id} className="inline-flex items-center gap-1.5 rounded-full bg-red-50 px-3 py-1.5 text-xs font-semibold text-[#DC2626]">
                  {badge.title}
                </span>
              ))}
            </div>
          )}
          <div className="mt-5 border-t border-slate-100 pt-4">
            <div className="flex items-center justify-between">
              <p className="text-sm font-semibold text-[#0F172A]">Recent donations</p>
              <Link href="/donor/certificates" className="text-xs font-semibold text-[#DC2626]">Certificates</Link>
            </div>
            {donations.length === 0 ? (
              <p className="mt-2 text-sm text-slate-500">No donation records yet.</p>
            ) : (
              <ul className="mt-2 space-y-2 text-sm">
                {donations.slice(0, 2).map((item) => (
                  <li key={item.id} className="flex items-center justify-between gap-2">
                    <span className="truncate text-slate-700">{item.hospital_name} · {formatDate(item.donation_date)}</span>
                    <StatusBadge value={item.verification_status} />
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Card>
      </div>

      <Card className="p-5">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-[#0F172A]">{t("donorDash.recentNotifications")} ({notifications.unread_count})</h2>
          <Link href="/donor/notifications" className="text-sm font-semibold text-[#DC2626]">{t("common.viewAll")}</Link>
        </div>
        {notifications.items.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">{t("notifUI.emptyAll")}</p>
        ) : (
          <ul className="mt-3 divide-y divide-slate-100">
            {notifications.items.slice(0, 3).map((item) => {
              const localized = translateNotification(item);
              return (
                <li key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm">
                  <div>
                    <p className="font-medium text-slate-900">{localized.title}</p>
                    <p className="text-xs text-slate-500">{localized.message}</p>
                  </div>
                  <span className="text-xs text-slate-400">{formatWhen(item.created_at)}</span>
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </div>
  );
}
