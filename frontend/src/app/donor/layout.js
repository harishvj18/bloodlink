import AppShell from "@/components/AppShell";

const items = [
  { href: "/donor", label: "Dashboard" },
  { href: "/donor/profile", label: "Profile" },
  { href: "/donor/requests", label: "Emergency requests" },
  { href: "/donor/responses", label: "My responses" },
  { href: "/donor/donations", label: "Donation history" },
  { href: "/donor/certificates", label: "Certificates" },
  { href: "/donor/achievements", label: "Achievements" },
  { href: "/donor/notifications", label: "Notifications" },
  { href: "/donor/settings", label: "Settings" },
];

export const metadata = { title: "Donor · BloodLink" };

export default function DonorLayout({ children }) {
  return (
    <AppShell role="donor" items={items}>
      {children}
    </AppShell>
  );
}
