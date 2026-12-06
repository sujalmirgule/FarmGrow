import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./en";
import mr from "./mr";

const stored = typeof localStorage !== "undefined" ? localStorage.getItem("fg_lang") : null;

void i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, mr: { translation: mr } },
  lng: stored === "mr" ? "mr" : "en",
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});

i18n.on("languageChanged", (lng) => {
  localStorage.setItem("fg_lang", lng);
  document.documentElement.lang = lng;
});
document.documentElement.lang = i18n.language;

export default i18n;
