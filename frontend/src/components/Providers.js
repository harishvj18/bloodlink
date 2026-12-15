"use client";

import { AuthProvider } from "@/context/AuthContext";
import { I18nProvider } from "@/context/I18nContext";
import { LocationShareProvider } from "@/context/LocationShareContext";
import { ToastProvider } from "@/context/ToastContext";

export default function Providers({ children }) {
  return (
    <I18nProvider>
      <AuthProvider>
        <ToastProvider>
          <LocationShareProvider>{children}</LocationShareProvider>
        </ToastProvider>
      </AuthProvider>
    </I18nProvider>
  );
}
