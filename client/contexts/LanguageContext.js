"use client";

import React, { createContext, useContext, useState, useEffect } from "react";
import { Heart } from "lucide-react";

const LanguageContext = createContext();

export function LanguageProvider({ children, initialLocale = "en" }) {
  const [locale, setLocale] = useState(() => {
    if (typeof window !== "undefined") {
      return localStorage.getItem("preferred-language") || initialLocale;
    }
    return initialLocale;
  });
  const [messages, setMessages] = useState({});
  const [isReady, setIsReady] = useState(false);
  const [loaderShownAt] = useState(() => Date.now());

  useEffect(() => {
    let timeoutId;
    const loadMessages = async () => {
      try {
        setIsReady(false);
        const messages = await import(`../messages/${locale}.json`);
        setMessages(messages.default);
      } catch (error) {
        console.error("Failed to load messages:", error);
        // Fallback to English
        const fallbackMessages = await import("../messages/en.json");
        setMessages(fallbackMessages.default);
      } finally {
        const elapsed = Date.now() - loaderShownAt;
        const remaining = Math.max(0, 1000 - elapsed);
        timeoutId = setTimeout(() => setIsReady(true), remaining);
      }
    };

    loadMessages();
    return () => {
      if (timeoutId) {
        clearTimeout(timeoutId);
      }
    };
  }, [locale]);

  const changeLanguage = (newLocale) => {
    setLocale(newLocale);
    // Save to localStorage for persistence
    if (typeof window !== "undefined") {
      localStorage.setItem("preferred-language", newLocale);
    }
  };

  return (
    <LanguageContext.Provider
      value={{ locale, messages, changeLanguage, isReady }}
    >
      {isReady ? (
        children
      ) : (
        <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950">
          <div className="flex flex-col items-center gap-4 animate-fade-in-up">
            <div className="relative">
              <div className="absolute inset-0 rounded-2xl bg-emerald-400/20 blur-xl animate-pulse" />
              <div className="relative w-16 h-16 bg-gradient-to-br from-blue-600 to-green-600 rounded-2xl flex items-center justify-center shadow-lg">
                <Heart className="w-8 h-8 text-white" />
              </div>
            </div>
            <div className="text-center text-2xl font-semibold tracking-tight text-slate-900 dark:text-white">
              CardioFed
            </div>
          </div>
        </div>
      )}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error("useLanguage must be used within a LanguageProvider");
  }
  return context;
}
