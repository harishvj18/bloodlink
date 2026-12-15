import AppShell from "@/components/AppShell";

const items = [
  { href: "/hospital", label: "Dashboard" },
  { href: "/hospital/profile", label: "Hospital profile" },
  { href: "/hospital/verification", label: "Verification" },
  { href: "/hospital/search", label: "Donor search" },
  { href: "/hospital/requests", label: "Requests" },
  { href: "/hospital/requests/new", label: "New request" },
  { href: "/hospital/inventory", label: "Blood inventory" },
  { href: "/hospital/donations", label: "Donations" },
  { href: "/hospital/notifications", label: "Notifications" },
  { href: "/hospital/settings", label: "Settings" },
];

export const metadata = { title: "Hospital · BloodLink" };

export default function HospitalLayout({ children }) {
  return (
    <AppShell role="hospital" items={items}>
      {children}
    </AppShell>
  );
}
