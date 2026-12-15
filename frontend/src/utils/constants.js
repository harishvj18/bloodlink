export const BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];

export const DISCLAIMER =
  "BloodLink coordinates donors; medical decisions are made by healthcare professionals.";

export function homeForRole(role) {
  if (role === "hospital") return "/hospital";
  if (role === "admin") return "/admin";
  return "/donor";
}

export function formatDate(value) {
  if (!value) return "Not recorded";
  const raw = String(value).slice(0, 10);
  const [year, month, day] = raw.split("-");
  if (!year || !month || !day) return String(value);
  return new Date(Number(year), Number(month) - 1, Number(day)).toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function formatWhen(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function formatRelativeTime(value) {
  if (!value) return "";
  const iso = String(value).endsWith("Z") ? value : `${value}Z`;
  const time = new Date(iso).getTime();
  if (Number.isNaN(time)) return formatWhen(value);
  const diffSec = Math.max(0, Math.floor((Date.now() - time) / 1000));
  if (diffSec < 60) return "just now";
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin} min ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr} hr ago`;
  const diffDays = Math.floor(diffHr / 24);
  if (diffDays < 7) return `${diffDays} day${diffDays === 1 ? "" : "s"} ago`;
  return formatWhen(value);
}

export function formatSecondsAgo(value) {
  if (!value) return "";
  const iso = String(value).endsWith("Z") ? value : `${value}Z`;
  const time = new Date(iso).getTime();
  if (Number.isNaN(time)) return "";
  const diffSec = Math.max(0, Math.floor((Date.now() - time) / 1000));
  if (diffSec < 60) return `updated ${diffSec} second${diffSec === 1 ? "" : "s"} ago`;
  const diffMin = Math.floor(diffSec / 60);
  return `updated ${diffMin} min ago`;
}

export function blockedMessage(status) {
  if (status === "rejected") {
    return "Your hospital verification was rejected. Donor search and emergency requests are unavailable.";
  }
  if (status === "pending") {
    return "Your hospital verification is pending. Donor search and emergency requests unlock after approval.";
  }
  return "Your hospital is not verified. Donor search and emergency requests are unavailable.";
}
