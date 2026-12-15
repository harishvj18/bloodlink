"use client";

import { useI18n } from "@/context/I18nContext";

const OPTIONS = [
  { code: "en", label: "EN" },
  { code: "hi", label: "हिन्दी" },
  { code: "kn", label: "ಕನ್ನಡ" },
];

export default function LanguageSwitcher() {
  const { lang, setLang } = useI18n();

  return (
    <div className="inline-flex items-center rounded-xl border border-slate-200 bg-white p-0.5 text-xs shadow-sm" role="group" aria-label="Language selector">
      {OPTIONS.map((opt) => (
        <button
          key={opt.code}
          type="button"
          onClick={() => setLang(opt.code)}
          className={`rounded-lg px-2 py-1 font-semibold transition ${
            lang === opt.code ? "bg-[#0F172A] text-white" : "text-slate-600 hover:text-slate-900"
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}
