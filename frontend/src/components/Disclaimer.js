"use client";

import { useI18n } from "@/context/I18nContext";

export default function Disclaimer({ className = "" }) {
  const { t } = useI18n();
  return <p className={`text-xs leading-5 text-slate-500 ${className}`}>{t("disclaimer")}</p>;
}
