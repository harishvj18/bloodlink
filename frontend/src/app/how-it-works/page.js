import Link from "next/link";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import Disclaimer from "@/components/Disclaimer";
import { Button, Card } from "@/components/ui";

export const metadata = { title: "How it works · BloodLink" };

const roles = [
  {
    name: "1. Donors",
    points: [
      "Register with blood group, city, area, and optional coordinates.",
      "Toggle donation availability anytime from the dashboard.",
      "Review matching emergency requests and record Accept or Decline.",
      "View verified donation history, milestone badges, and PDF certificates.",
    ],
  },
  {
    name: "2. Hospitals",
    points: [
      "Submit hospital license, address, and contact person for verification.",
      "Once approved, search donors by blood group, city, area, availability, and distance.",
      "Create emergency requests and track responses on a structured timeline.",
      "Confirm completed donations so donors receive verified records and certificates.",
    ],
  },
  {
    name: "3. Administrators",
    points: [
      "Review hospital credentials and approve or reject verification requests.",
      "Monitor system-wide emergency requests and donation verification records.",
      "Manage user accounts and suspend suspicious activity when necessary.",
      "Inspect database-backed platform analytics and send announcements.",
    ],
  },
];

export default function HowItWorksPage() {
  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <Navbar />
      <main className="mx-auto max-w-5xl space-y-8 px-4 py-16 sm:px-6">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wider text-[#DC2626]">Workflow</p>
          <h1 className="mt-3 text-4xl font-semibold tracking-tight text-[#0F172A]">How BloodLink works</h1>
          <p className="mt-3 max-w-2xl text-base leading-7 text-slate-600">
            Every workflow is role-gated and audited, from hospital verification through emergency request fulfillment and certificate issuance.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-3">
          {roles.map((role) => (
            <Card key={role.name} className="p-6">
              <h2 className="text-lg font-semibold text-[#0F172A]">{role.name}</h2>
              <ul className="mt-4 space-y-2.5 text-sm leading-6 text-slate-600">
                {role.points.map((point) => (
                  <li key={point} className="flex gap-2">
                    <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#DC2626]" />
                    <span>{point}</span>
                  </li>
                ))}
              </ul>
            </Card>
          ))}
        </div>

        <Card className="p-6">
          <h2 className="text-lg font-semibold text-[#0F172A]">QR Code Emergency Coordination</h2>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            Hospitals and coordinators can display the BloodLink QR code on emergency desks. Scanning opens the BloodLink QR portal or certificate verification page without storing any personal donor data inside the QR payload.
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <Link href="/qr"><Button>Open QR access page</Button></Link>
            <Link href="/verify"><Button variant="secondary">Verify a certificate</Button></Link>
          </div>
        </Card>

        <Disclaimer />
      </main>
      <Footer />
    </div>
  );
}
