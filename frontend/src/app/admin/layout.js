import AppShell from "@/components/AppShell";

const items = [
  { href: "/admin", label: "Dashboard" },
  { href: "/admin/hospitals", label: "Hospitals" },
  { href: "/admin/users", label: "Users" },
  { href: "/admin/requests", label: "Requests" },
  { href: "/admin/donations", label: "Donations" },
  { href: "/admin/analytics", label: "Analytics" },
  { href: "/admin/outbox", label: "Alert outbox" },
  { href: "/admin/audit", label: "Audit log" },
  { href: "/admin/notifications", label: "Notifications" },
  { href: "/admin/settings", label: "Settings" },
];

export const metadata = { title: "Admin · BloodLink" };

export default function AdminLayout({ children }) {
  return (
    <AppShell role="admin" items={items}>
      {children}
    </AppShell>
  );
}
