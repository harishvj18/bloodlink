"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, withQuery } from "@/services/api";
import { useAuth } from "@/context/AuthContext";
import { useI18n } from "@/context/I18nContext";
import { useToast } from "@/context/ToastContext";
import { formatRelativeTime } from "@/utils/constants";
import { resolveNotificationHref } from "@/components/NotificationBell";
import { Button, Card, EmptyState, PageSkeletons } from "@/components/ui";

const PAGE_SIZE = 20;

export default function NotificationsView() {
  const { user } = useAuth();
  const { t, translateNotification } = useI18n();
  const { push } = useToast();
  const router = useRouter();
  const [data, setData] = useState(null);
  const [filter, setFilter] = useState("all");
  const [loadingMore, setLoadingMore] = useState(false);
  const [perm, setPerm] = useState("unsupported");

  useEffect(() => {
    if (typeof window !== "undefined" && "Notification" in window) {
      setPerm(window.Notification.permission);
    }
  }, []);

  const load = useCallback(
    (offset = 0, append = false) => {
      const path = withQuery("/notifications", {
        limit: PAGE_SIZE,
        offset,
        unread_only: filter === "unread" ? "true" : "",
      });
      api(path)
        .then((next) => {
          if (!append) {
            setData(next);
          } else {
            setData((prev) => ({
              ...next,
              items: [...(prev?.items || []), ...next.items],
            }));
          }
        })
        .catch((error) => push(error.message, "error"))
        .finally(() => setLoadingMore(false));
    },
    [filter, push]
  );

  useEffect(() => {
    setData(null);
    load(0, false);
  }, [load]);

  async function enableAlerts() {
    if (typeof window === "undefined" || !("Notification" in window)) return;
    try {
      const result = await window.Notification.requestPermission();
      setPerm(result);
    } catch {}
  }

  async function markRead(id) {
    try {
      await api(`/notifications/${id}/read`, { method: "PATCH" });
      load(0, false);
    } catch (error) {
      push(error.message, "error");
    }
  }

  async function openNotification(item) {
    if (!item.is_read) {
      try {
        await api(`/notifications/${item.id}/read`, { method: "PATCH" });
      } catch {}
    }
    router.push(resolveNotificationHref(item, user?.role));
  }

  async function markAll() {
    try {
      await api("/notifications/read-all", { method: "PATCH" });
      push(t("common.markAllRead"), "success");
      load(0, false);
    } catch (error) {
      push(error.message, "error");
    }
  }

  if (!data) return <PageSkeletons />;

  const hasMore = data.items.length < data.total;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">{t("notifUI.title")}</h1>
          <p className="mt-1 text-sm text-slate-600">
            {t("notifUI.unreadCount", { count: data.unread_count })}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {perm === "default" ? (
            <Button variant="secondary" onClick={enableAlerts}>{t("common.enableAlerts")}</Button>
          ) : null}
          {["all", "unread"].map((option) => (
            <Button
              key={option}
              variant={filter === option ? "navy" : "secondary"}
              onClick={() => setFilter(option)}
            >
              {t(`notifUI.${option}`)}
            </Button>
          ))}
          {data.unread_count > 0 ? (
            <Button onClick={markAll}>{t("common.markAllRead")}</Button>
          ) : null}
        </div>
      </div>

      {data.items.length === 0 ? (
        <EmptyState
          title={filter === "unread" ? t("notifUI.emptyUnread") : t("notifUI.emptyAll")}
          body={t("notifUI.emptyBody")}
        />
      ) : (
        <div className="space-y-3">
          {data.items.map((item) => {
            const localized = translateNotification(item);
            return (
              <Card key={item.id} className={`p-5 ${item.is_read ? "" : "border-red-200 bg-red-50/30"}`}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      {!item.is_read ? <span className="h-2.5 w-2.5 rounded-full bg-[#DC2626]" /> : null}
                      {item.urgency === "critical" ? (
                        <span className="rounded-full bg-[#DC2626] px-2.5 py-0.5 text-xs font-semibold text-white">
                          {t("common.critical")}
                        </span>
                      ) : null}
                      <button
                        type="button"
                        onClick={() => openNotification(item)}
                        className="text-left font-semibold text-[#0F172A] hover:text-[#DC2626]"
                      >
                        {localized.title}
                      </button>
                      {item.is_demo ? (
                        <span className="rounded-full bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800">
                          {t("common.demoData")}
                        </span>
                      ) : null}
                    </div>
                    <p className="mt-1 text-sm leading-6 text-slate-600">{localized.message}</p>
                    <p className="mt-2 text-xs text-slate-400">{formatRelativeTime(item.created_at)}</p>
                  </div>
                  <div className="flex gap-2">
                    <Button variant="secondary" onClick={() => openNotification(item)}>
                      {t("common.open")}
                    </Button>
                    {!item.is_read ? (
                      <Button variant="ghost" onClick={() => markRead(item.id)}>
                        {t("common.markRead")}
                      </Button>
                    ) : null}
                  </div>
                </div>
              </Card>
            );
          })}
          {hasMore ? (
            <div className="pt-2 text-center">
              <Button
                variant="secondary"
                disabled={loadingMore}
                onClick={() => {
                  setLoadingMore(true);
                  load(data.items.length, true);
                }}
              >
                {loadingMore ? t("common.loading") : t("notifUI.loadMore")}
              </Button>
            </div>
          ) : null}
        </div>
      )}
    </div>
  );
}
