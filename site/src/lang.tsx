import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { DICT, LANGS, type Dict, type Lang } from "@/content";

const KEY = "northcut-lang";
const isLang = (v: string | null): v is Lang => !!v && (LANGS as string[]).includes(v);

function initialLang(): Lang {
  try {
    const q = new URLSearchParams(window.location.search).get("lang");
    if (isLang(q)) return q;
  } catch {
    /* ignore */
  }
  try {
    const saved = window.localStorage.getItem(KEY);
    if (isLang(saved)) return saved;
  } catch {
    /* storage can be blocked */
  }
  // Russian first for Lasnamäe salons, Estonian when the browser asks for it.
  return (navigator.language || "").toLowerCase().startsWith("et") ? "et" : "ru";
}

type Ctx = { lang: Lang; t: Dict; setLang: (l: Lang) => void };
const LangContext = createContext<Ctx | null>(null);

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(initialLang);

  useEffect(() => {
    document.documentElement.lang = lang;
    document.title = DICT[lang].title;
    try {
      window.localStorage.setItem(KEY, lang);
    } catch {
      /* storage can be blocked */
    }
  }, [lang]);

  return <LangContext.Provider value={{ lang, t: DICT[lang], setLang }}>{children}</LangContext.Provider>;
}

export function useLang() {
  const ctx = useContext(LangContext);
  if (!ctx) throw new Error("useLang must be used inside LangProvider");
  return ctx;
}
