// lib/i18n.js
'use client'; // important in Next.js 13+ App Router

import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

// import translations
import en from './locales/en/common.json';
import hi from './locales/hi/common.json';
import mr from './locales/mr/common.json';
import ta from './locales/ta/common.json';

i18n
  .use(initReactI18next) // removed LanguageDetector for now
  .init({
    resources: {
      en: { translation: en },
      hi: { translation: hi },
      mr: { translation: mr },
      ta: { translation: ta },
    },
    fallbackLng: 'en',
    debug: false,
    interpolation: {
      escapeValue: false,
    },
  });

export default i18n;
