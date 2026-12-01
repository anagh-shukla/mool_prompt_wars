"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import enMessages from "@/messages/en.json";
import hiMessages from "@/messages/hi.json";

export type Locale = "en" | "hi";
export type Theme = "light" | "dark";
type Messages = typeof enMessages;

interface UiContextValue {
  locale: Locale;
  toggleLocale: () => void;
  t: (key: keyof Messages) => string;
  theme: Theme;
  toggleTheme: () => void;
}

const UiContext = createContext<UiContextValue | null>(null);

export function UiProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocale] = useState<Locale>("en");
  const [theme, setTheme] = useState<Theme>("light");

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  useEffect(() => {
    const prefersDark =
      typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-color-scheme: dark)").matches;
    if (prefersDark) {
      setTheme("dark");
    }
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, [theme]);

  const messages = locale === "hi" ? hiMessages : enMessages;

  return (
    <UiContext.Provider
      value={{
        locale,
        toggleLocale: () => setLocale((prev) => (prev === "en" ? "hi" : "en")),
        t: (key) => messages[key],
        theme,
        toggleTheme: () => setTheme((prev) => (prev === "light" ? "dark" : "light")),
      }}
    >
      {children}
    </UiContext.Provider>
  );
}

export function useUi(): UiContextValue {
  const ctx = useContext(UiContext);
  if (!ctx) {
    throw new Error("useUi must be used inside UiProvider");
  }
  return ctx;
}
