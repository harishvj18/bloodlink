"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { homeForRole } from "@/utils/constants";
import { PageSkeletons } from "@/components/ui";

export default function AuthGate({ role, children }) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (loading) return;
    if (!user) {
      router.replace("/login");
      return;
    }
    if (role && user.role !== role) {
      router.replace(homeForRole(user.role));
    }
  }, [loading, user, role, router]);

  if (loading || !user || (role && user.role !== role)) {
    return (
      <div className="min-h-screen bg-[#F8FAFC] p-8">
        <PageSkeletons />
      </div>
    );
  }

  return children;
}
