import React from 'react';
import { NavLink } from 'react-router-dom';
import { useTheme } from '../../context/ThemeContext';
import { 
  Menu, 
  Sparkles, 
  Terminal, 
  Sun,
  Moon,
  Monitor
} from 'lucide-react';

export default function Header({ title, subtitle, onMenuToggle }) {
  const { themeMode, resolvedTheme, setTheme } = useTheme();
  const cycleTheme = () => {
    const next = themeMode === 'dark' ? 'light' : themeMode === 'light' ? 'system' : 'dark';
    setTheme(next);
  };
  return (
    <header className="h-16 border-b border-navy-800/80 bg-navy-950/80 lg:bg-navy-900/60 backdrop-blur-xl sticky top-0 z-30 px-4 sm:px-6 lg:px-8 flex items-center justify-between transition-colors">
      {/* Left: Mobile hamburger & Page Title */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onMenuToggle}
          className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-navy-800 lg:hidden"
          aria-label="Toggle navigation drawer"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="min-w-0">
          <h1 className="text-base sm:text-lg font-bold text-white tracking-tight truncate flex items-center gap-2">
            {title}
          </h1>
          {subtitle && (
            <p className="text-xs text-slate-400 truncate hidden sm:block">
              {subtitle}
            </p>
          )}
        </div>
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-2.5 sm:gap-4">
        <button
          type="button"
          onClick={cycleTheme}
          title={`Theme: ${themeMode} (click to switch)`}
          className="p-2 rounded-xl bg-navy-900/80 border border-navy-800 text-slate-300 hover:border-brand-blue/40 transition flex items-center gap-1.5 text-xs font-semibold"
        >
          {themeMode === 'system' ? (
            <Monitor className="w-3.5 h-3.5 text-brand-cyan" />
          ) : resolvedTheme === 'dark' ? (
            <Moon className="w-3.5 h-3.5 text-brand-cyan" />
          ) : (
            <Sun className="w-3.5 h-3.5 text-amber-500" />
          )}
          <span className="hidden lg:inline capitalize text-[11px]">{themeMode}</span>
        </button>

        {/* Quick Launch Playground Link */}
        <NavLink
          to="/playground"
          className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-brand-blue hover:bg-blue-600 text-white text-xs font-semibold shadow-md shadow-brand-blue/20 transition group"
        >
          <Terminal className="w-3.5 h-3.5 group-hover:scale-110 transition-transform" />
          <span>Console</span>
        </NavLink>

        {/* Currency Indicator Pill (₹ INR) */}
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-semibold font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
          <span className="font-bold">₹ INR</span>
          <span className="text-[10px] text-emerald-500 hidden md:inline">Enabled</span>
        </div>

        {/* Live Router Status */}
        <div className="hidden md:flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-blue/10 border border-brand-blue/20 text-brand-cyan text-xs font-medium">
          <Sparkles className="w-3.5 h-3.5 text-brand-cyan" />
          <span>Cost-Aware Gateway</span>
        </div>
      </div>
    </header>
  );
}
