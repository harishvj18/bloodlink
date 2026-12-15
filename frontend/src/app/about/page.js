import Link from "next/link";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import Disclaimer from "@/components/Disclaimer";
import { Button, Card } from "@/components/ui";

export const metadata = { title: "About · BloodLink" };

export default function AboutPage() {
  return (
    <div className="min-h-screen bg-white">
      <Navbar />
      <main className="mx-auto max-w-4xl space-y-8 px-4 py-16 sm:px-6">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wider text-[#DC2626]">About BloodLink</p>
          <h1 className="mt-3 text-4xl font-semibold tracking-tight text-[#0F172A]">
            Structured emergency blood donor coordination.
          </h1>
          <p className="mt-4 text-base leading-7 text-slate-600">
            BloodLink is a web-based emergency blood donor coordination platform connecting voluntary donors, verified hospitals, and platform administrators in one transparent system.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <Card className="p-6">
            <h2 className="font-semibold text-[#0F172A]">Privacy by default</h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              Donor phone numbers, email addresses, and street addresses are never shown in public search results or QR codes.
            </p>
          </Card>
          <Card className="p-6">
            <h2 className="font-semibold text-[#0F172A]">Verified hospitals only</h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              Only hospitals approved by an administrator can search donors, post emergency requests, or confirm donations.
            </p>
          </Card>
          <Card className="p-6">
            <h2 className="font-semibold text-[#0F172A]">Verified records</h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              Donation counts, milestone badges, and downloadable PDF certificates update only after formal verification.
            </p>
          </Card>
        </div>

        <Disclaimer />

        <div className="flex flex-wrap gap-3">
          <Link href="/register"><Button>Get started</Button></Link>
          <Link href="/how-it-works"><Button variant="secondary">See how it works</Button></Link>
        </div>
      </main>
      <Footer />
    </div>
  );
}
