import { createContext, useContext, useState } from "react";
import en from "../locales/en.json";

// CampusPulse is English only. t() looks up UI text in locales/en.json and
// falls back to the given default (or the last key part) when a key is missing.
const LanguageContext = createContext(null);

export const LanguageProvider = ({ children }) => {
  const [hasSeenSpeechTip, setHasSeenSpeechTip] = useState(() => {
    return localStorage.getItem("campus_pulse_speech_tip_seen") === "true";
  });

  const dismissSpeechTip = () => {
    setHasSeenSpeechTip(true);
    localStorage.setItem("campus_pulse_speech_tip_seen", "true");
  };

  const t = (path, paramsOrFallback = {}) => {
    if (!path) return "";
    const keys = path.split(".");
    let current = en;
    for (const key of keys) {
      if (current && typeof current === "object" && key in current) {
        current = current[key];
      } else {
        return typeof paramsOrFallback === "string"
          ? paramsOrFallback
          : keys[keys.length - 1];
      }
    }

    if (typeof current === "string") {
      if (typeof paramsOrFallback === "object") {
        let str = current;
        for (const [paramKey, paramVal] of Object.entries(paramsOrFallback)) {
          str = str.replace(new RegExp(`\\{${paramKey}\\}`, "g"), paramVal);
        }
        return str;
      }
      return current;
    }

    return typeof paramsOrFallback === "string"
      ? paramsOrFallback
      : keys[keys.length - 1];
  };

  return (
    <LanguageContext.Provider value={{ t, hasSeenSpeechTip, dismissSpeechTip }}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error("useLanguage must be used within a LanguageProvider");
  }
  return context;
};
