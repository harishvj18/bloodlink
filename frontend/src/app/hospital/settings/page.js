"use client";

import Link from "next/link";
import { useAuth } from "@/context/AuthContext";
import SettingsPasswordCard from "@/components/SettingsPasswordCard";
import { Button, Card } from "@/components/ui";

export default function HospitalSettingsPage() {
  const { user } = useAuth();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[#0F172A]">Hospital settings</h1>
        <p className="mt-1 text-sm text-slate-600">Manage password and review account credentials.</p>
      </div>
      <Card className="p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-[#0F172A]">{user?.hospital_profile?.hospital_name || user?.name}</p>
          <p className="text-sm text-slate-500">{user?.email} · {user?.phone}</p>
        </div>
        <Link href="/hospital/profile"><Button variant="secondary">Edit hospital profile</Button></Link>
      </Card>
      <SettingsPasswordCard />
    </div>
  );
}
