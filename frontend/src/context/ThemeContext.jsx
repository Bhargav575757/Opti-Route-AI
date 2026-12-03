import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import api from '../services/api';

const ThemeContext = createContext({
  themeMode: 'dark',
  resolvedTheme: 'dark',
  setTheme: () => {},
});

const STORAGE_KEY = 'optiroute_theme';
const VALID_MODES = new Set(['light', 'dark', 'system']);

function getSystemPrefersDark() {
  if (typeof window === 'undefined' || !window.matchMedia) return true;
  return window.matchMedia('(prefers-color-scheme: dark)').matches;
}

function resolveThemeMode(mode) {
  if (mode === 'system') {
    return getSystemPrefersDark() ? 'dark' : 'light';
  }
  return mode === 'light' ? 'light' : 'dark';
}

function applyThemeToDocument(resolved) {
  if (typeof document === 'undefined') return;
  const root = document.documentElement;
  root.classList.remove('light', 'dark');
  root.classList.add(resolved);
  root.style.colorScheme = resolved;
}

export function ThemeProvider({ children }) {
  const [themeMode, setThemeMode] = useState(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    return VALID_MODES.has(saved) ? saved : 'dark';
  });
  const [resolvedTheme, setResolvedTheme] = useState(() => resolveThemeMode(
    VALID_MODES.has(localStorage.getItem(STORAGE_KEY))
      ? localStorage.getItem(STORAGE_KEY)
      : 'dark'
  ));

  // Apply immediately whenever themeMode changes
  useEffect(() => {
    const resolved = resolveThemeMode(themeMode);
    setResolvedTheme(resolved);
    applyThemeToDocument(resolved);
  }, [themeMode]);

  // Listen to OS color-scheme changes when in 'system' mode
  useEffect(() => {
    if (themeMode !== 'system' || typeof window === 'undefined' || !window.matchMedia) {
      return undefined;
    }
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    const handleChange = () => {
      const resolved = media.matches ? 'dark' : 'light';
      setResolvedTheme(resolved);
      applyThemeToDocument(resolved);
    };
    media.addEventListener('change', handleChange);
    return () => media.removeEventListener('change', handleChange);
  }, [themeMode]);

  // Sync authenticated user's saved theme preference from backend on mount and on login
  useEffect(() => {
    const applyUserPref = (user) => {
      const backendPref = user?.theme_preference;
      if (VALID_MODES.has(backendPref)) {
        setThemeMode(backendPref);
        localStorage.setItem(STORAGE_KEY, backendPref);
      }
    };

    const handleAuthChanged = (e) => {
      if (e?.detail) {
        applyUserPref(e.detail);
      }
    };

    window.addEventListener('optiroute-auth-changed', handleAuthChanged);

    const token = localStorage.getItem('optiroute_token');
    if (token) {
      api.get('/auth/me')
        .then((res) => {
          const localSaved = localStorage.getItem(STORAGE_KEY);
          if (!localSaved) {
            applyUserPref(res?.data);
          }
        })
        .catch(() => {});
    }

    return () => window.removeEventListener('optiroute-auth-changed', handleAuthChanged);
  }, []);

  const setTheme = useCallback((nextMode) => {
    const normalized = VALID_MODES.has(nextMode) ? nextMode : 'dark';
    setThemeMode(normalized);
    localStorage.setItem(STORAGE_KEY, normalized);

    const resolved = resolveThemeMode(normalized);
    setResolvedTheme(resolved);
    applyThemeToDocument(resolved);

    const token = localStorage.getItem('optiroute_token');
    if (token) {
      api.put('/auth/preferences', { theme_preference: normalized }).catch(() => {});
    }
  }, []);

  return (
    <ThemeContext.Provider value={{ themeMode, resolvedTheme, setTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  return useContext(ThemeContext);
}
