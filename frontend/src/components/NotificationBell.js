"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { useI18n } from "@/context/I18nContext";
import { useToast } from "@/context/ToastContext";
import { formatRelativeTime } from "@/utils/constants";

function sortNotifications(items) {
  return [...items].sort((a, b) => {
    const aCrit = a.urgency === "critical" ? 0 : 1;
    const bCrit = b.urgency === "critical" ? 0 : 1;
    if (aCrit !== bCrit) return aCrit - bCrit;
    return b.id - a.id;
  });
}

export function resolveNotificationHref(item, role) {
  if (item.request_id && (role === "donor" || role === "hospital")) {
    return `/${role}/requests/${item.request_id}`;
  }
  if (item.type === "certificate_ready" && role === "donor") {
    return "/donor/certificates";
  }
  if ((item.type === "donation_verified" || item.type === "donation_rejected") && role === "donor") {
    return "/donor/donations";
  }
  return item.link || (role ? `/${role}/notifications` : "/");
}

export default function NotificationBell() {
  const { user } = useAuth();
  const { t, translateNotification } = useI18n();
  const { push } = useToast();
  const router = useRouter();
  const [unreadCount, setUnreadCount] = useState(0);
  const [items, setItems] = useState([]);
  const [open, setOpen] = useState(false);
  const [perm, setPerm] = useState("unsupported");
  const prevUnreadRef = useRef(null);
  const boxRef = useRef(null);

  useEffect(() => {
    if (typeof window !== "undefined" && "Notification" in window) {
      setPerm(window.Notification.permission);
    }
  }, []);

  const loadList = useCallback(async () => {
    if (!user) return null;
    try {
      const data = await api("/notifications?limit=15");
      setUnreadCount(data.unread_count);
      setItems(sortNotifications(data.items).slice(0, 5));
      prevUnreadRef.current = data.unread_count;
      return data;
    } catch {
      return null;
    }
  }, [user]);

  const pollUnread = useCallback(async () => {
    if (!user) return;
    try {
      const res = await api("/notifications/unread-count");
      const next = res.unread_count;
      const prev = prevUnreadRef.current;
      setUnreadCount(next);
      if (prev !== null && next > prev) {
        const latest = await api("/notifications?limit=5");
        setItems(sortNotifications(latest.items).slice(0, 5));
        const newest = latest.items?.[0];
        if (newest) {
          const localized = translateNotification(newest);
          push(localized.title, "info");
          if (typeof window !== "undefined" && "Notification" in window && window.Notification.permission === "granted") {
            new window.Notification(localized.title, { body: localized.message });
          }
        }
      }
      prevUnreadRef.current = next;
    } catch {}
  }, [user, push]);

  useEffect(() => {
    loadList();
    const timer = setInterval(pollUnread, 15000);
    return () => clearInterval(timer);
  }, [loadList, pollUnread]);

  useEffect(() => {
    function handleOutside(event) {
      if (boxRef.current && !boxRef.current.contains(event.target)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  async function enableAlerts() {
    if (typeof window === "undefined" || !("Notification" in window)) return;
    try {
      const result = await window.Notification.requestPermission();
      setPerm(result);
    } catch {}
  }

  async function handleItemClick(item) {
    if (!item.is_read) {
      try {
        await api(`/notifications/${item.id}/read`, { method: "PATCH" });
        setUnreadCount((c) => Math.max(0, c - 1));
        setItems((current) => current.map((row) => (row.id === item.id ? { ...row, is_read: true } : row)));
      } catch {}
    }
    setOpen(false);
    router.push(resolveNotificationHref(item, user?.role));
  }

  async function markAll() {
    try {
      await api("/notifications/read-all", { method: "PATCH" });
      setUnreadCount(0);
      prevUnreadRef.current = 0;
      setItems((current) => current.map((row) => ({ ...row, is_read: true })));
    } catch {}
  }

  const allPath = user ? `/${user.role}/notifications` : "/";

  return (
    <div className="relative flex items-center gap-2" ref={boxRef}>
      {perm === "default" ? (
        <button
          type="button"
          onClick={enableAlerts}
          className="hidden rounded-xl border border-slate-200 bg-white px-2.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 sm:inline-flex"
        >
          {t("common.enableAlerts")}
        </button>
      ) : null}

      <button
        type="button"
        onClick={() => {
          const nextOpen = !open;
          setOpen(nextOpen);
          if (nextOpen) loadList();
        }}
        className="relative inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50"
        aria-label={t("nav.notifications")}
      >
        <svg viewBox="0 0 24 24" className="h-4 w-4 text-slate-600" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
          <path d="M13.73 21a2 2 0 0 1-3.46 0" />
        </svg>
        <span className="hidden sm:inline">{t("nav.notifications")}</span>
        {unreadCount > 0 ? (
          <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-[#DC2626] px-1.5 text-xs font-semibold text-white">
            {unreadCount}
          </span>
        ) : null}
      </button>

      {open ? (
        <div className="absolute right-0 top-full z-50 mt-2 w-80 rounded-2xl border border-slate-200 bg-white shadow-xl sm:w-96">
          <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
            <p className="text-sm font-semibold text-[#0F172A]">{t("nav.notifications")}</p>
            {unreadCount > 0 ? (
              <button type="button" onClick={markAll} className="text-xs font-semibold text-[#DC2626] hover:underline">
                {t("common.markAllRead")}
              </button>
            ) : null}
          </div>
          <div className="max-h-80 divide-y divide-slate-100 overflow-y-auto">
            {items.length === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-slate-500">{t("notifUI.emptyAll")}</p>
            ) : (
              items.map((item) => {
                const localized = translateNotification(item);
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleItemClick(item)}
                    className={`block w-full px-4 py-3 text-left text-sm transition hover:bg-slate-50 ${
                      item.is_read ? "bg-white" : "bg-red-50/40"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {item.urgency === "critical" ? (
                          <span className="rounded-full bg-[#DC2626] px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-white">
                            {t("common.critical")}
                          </span>
                        ) : null}
                        <span className="font-semibold text-[#0F172A]">{localized.title}</span>
                      </div>
                      {!item.is_read ? <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-[#DC2626]" /> : null}
                    </div>
                    <p className="mt-1 text-xs leading-5 text-slate-600">{localized.message}</p>
                    <p className="mt-1 text-[11px] text-slate-400">{formatRelativeTime(item.created_at)}</p>
                  </button>
                );
              })
            )}
          </div>
          <div className="border-t border-slate-100 px-4 py-2.5 text-center">
            <Link href={allPath} onClick={() => setOpen(false)} className="text-xs font-semibold text-[#DC2626] hover:underline">
              {t("common.viewAll")}
            </Link>
          </div>
        </div>
      ) : null}
    </div>
  );
}
