"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import en from "@/i18n/en.json";
import hi from "@/i18n/hi.json";
import kn from "@/i18n/kn.json";

const DICTS = { en, hi, kn };
const STORAGE_KEY = "bloodlink_lang";

function lookup(dict, key) {
  return key.split(".").reduce((acc, part) => (acc && acc[part] !== undefined ? acc[part] : undefined), dict);
}

function interpolate(template, params) {
  if (!params || typeof template !== "string") return template;
  return template.replace(/\{(\w+)\}/g, (_, name) =>
    params[name] !== undefined && params[name] !== null ? String(params[name]) : `{${name}}`
  );
}

const I18nContext = createContext(null);

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState("en");

  useEffect(() => {
    if (typeof window === "undefined") return;
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved && DICTS[saved]) {
      setLangState(saved);
      document.documentElement.lang = saved;
    }
  }, []);

  const setLang = useCallback((nextLang) => {
    if (!DICTS[nextLang]) return;
    setLangState(nextLang);
    if (typeof window !== "undefined") {
      localStorage.setItem(STORAGE_KEY, nextLang);
      document.documentElement.lang = nextLang;
    }
  }, []);

  const t = useCallback(
    (key, params) => {
      const dict = DICTS[lang] || en;
      const val = lookup(dict, key) ?? lookup(en, key) ?? key;
      return interpolate(val, params);
    },
    [lang]
  );

  const translateNotification = useCallback(
    (item) => {
      if (!item) return { title: "", message: "" };
      if (lang === "en" || !item.message_key) {
        return { title: item.title, message: item.message };
      }
      const dict = DICTS[lang] || en;
      const titleTpl = lookup(dict, `${item.message_key}.title`);
      const msgTpl = lookup(dict, `${item.message_key}.message`);
      if (!titleTpl || !msgTpl) {
        return { title: item.title, message: item.message };
      }
      return {
        title: interpolate(titleTpl, item.message_params || {}),
        message: interpolate(msgTpl, item.message_params || {}),
      };
    },
    [lang]
  );

  return (
    <I18nContext.Provider value={{ lang, setLang, t, translateNotification }}>
      {children}
    </I18nContext.Provider>
  );
}

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) {
    throw new Error("useI18n must be used within I18nProvider");
  }
  return ctx;
}
