import React, { useEffect, useState } from 'react';
import { NavLink, useNavigate, useLocation } from 'react-router-dom';
import { authService } from '../../services/authService';
import { 
  LayoutDashboard, 
  Terminal, 
  GitFork, 
  Cpu, 
  Database, 
  BarChart3, 
  MessageSquare, 
  Settings, 
  CreditCard,
  User, 
  Zap, 
  LogOut,
  LogIn,
  ExternalLink,
  ChevronRight,
  ShieldCheck,
  X,
  Gauge
} from 'lucide-react';

const navGroups = [
  {
    title: 'OPERATIONS',
    items: [
      { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard, badge: null },
      { name: 'AI Playground', path: '/playground', icon: Terminal, badge: 'Interactive' },
      { name: 'Intelligent Routing', path: '/routing', icon: GitFork, badge: null },
    ]
  },
  {
    title: 'PLATFORM ENGINE',
    items: [
      { name: 'Model Registry', path: '/models', icon: Cpu, badge: '10 Models' },
      { name: 'Cache Memory', path: '/cache', icon: Database, badge: 'Redis' },
      { name: 'Telemetry & Analytics', path: '/analytics', icon: BarChart3, badge: null },
      { name: 'Usage & Limits', path: '/usage', icon: Gauge, badge: 'Screen Time' },
    ]
  },
  {
    title: 'ACCOUNT & SYSTEM',
    items: [
      { name: 'Feedback Audit', path: '/feedback', icon: MessageSquare, badge: null },
      { name: 'Subscription', path: '/subscription', icon: CreditCard, badge: 'INR ₹' },
      { name: 'Developer Profile', path: '/profile', icon: User, badge: null },
      { name: 'System Controls', path: '/settings', icon: Settings, badge: null },
    ]
  }
];

export default function Sidebar({ mobileOpen, setMobileOpen }) {
  const [currentUser, setCurrentUser] = useState(null);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    authService.getCurrentUser()
      .then(setCurrentUser)
      .catch(() => setCurrentUser(null));
  }, [location.pathname]);

  const handleLogout = () => {
    authService.logout();
    setCurrentUser(null);
    navigate('/login');
  };

  const closeMobile = () => {
    if (setMobileOpen) setMobileOpen(false);
  };

  return (
    <>
      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div 
          onClick={closeMobile}
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden"
        />
      )}

      {/* Sidebar Container */}
      <aside className={`
        fixed top-0 bottom-0 left-0 z-50 w-64 bg-navy-950/95 lg:bg-navy-900/90 backdrop-blur-xl border-r border-navy-800/80
        flex flex-col select-none transition-transform duration-300 ease-in-out
        ${mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}
      `}>
        {/* Brand Header */}
        <div className="h-16 px-5 border-b border-navy-800/80 flex items-center justify-between">
          <NavLink to="/" onClick={closeMobile} className="flex items-center gap-3 group">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-brand-blue to-brand-cyan flex items-center justify-center shadow-md shadow-brand-blue/20 group-hover:scale-105 transition-transform">
              <Zap className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-extrabold text-sm text-white tracking-tight">OptiRoute</span>
                <span className="px-1.5 py-0.2 rounded text-[10px] font-bold bg-brand-blue/20 text-brand-cyan border border-brand-blue/30 uppercase">AI</span>
              </div>
              <p className="text-[10px] text-slate-400 font-medium">Smart LLM Gateway</p>
            </div>
          </NavLink>

          {/* Mobile close button */}
          <button 
            onClick={closeMobile}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800 lg:hidden"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Quick Website Switcher Link */}
        <div className="px-3 pt-3">
          <NavLink 
            to="/" 
            className="flex items-center justify-between px-3 py-2 rounded-xl bg-navy-950/60 border border-navy-800/80 text-xs font-semibold text-slate-300 hover:text-white hover:border-brand-blue/40 transition group"
          >
            <span className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              <span>Public Landing Page</span>
            </span>
            <ExternalLink className="w-3.5 h-3.5 text-slate-500 group-hover:text-brand-cyan transition-colors" />
          </NavLink>
        </div>

        {/* Navigation Group Sections */}
        <nav className="flex-1 px-3 py-3 space-y-5 overflow-y-auto">
          {navGroups.map((group) => (
            <div key={group.title} className="space-y-1">
              <div className="px-3 text-[10px] font-bold uppercase tracking-wider text-slate-500">
                {group.title}
              </div>
              {group.items.map((item) => {
                const Icon = item.icon;
                const isActive = location.pathname === item.path || (item.path === '/dashboard' && location.pathname === '/');
                return (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    onClick={closeMobile}
                    className={`
                      flex items-center justify-between px-3 py-2 rounded-xl text-xs font-medium transition-all duration-150 group
                      ${isActive 
                        ? 'bg-brand-blue/15 text-brand-cyan font-semibold border border-brand-blue/30 shadow-sm shadow-brand-blue/10' 
                        : 'text-slate-400 hover:text-slate-100 hover:bg-navy-800/60'
                      }
                    `}
                  >
                    <div className="flex items-center gap-2.5">
                      <Icon className={`w-4 h-4 transition-colors ${isActive ? 'text-brand-cyan' : 'text-slate-400 group-hover:text-slate-200'}`} />
                      <span>{item.name}</span>
                    </div>
                    {item.badge && (
                      <span className={`text-[10px] font-semibold px-1.5 py-0.5 rounded-full ${
                        isActive ? 'bg-brand-cyan/20 text-brand-cyan' : 'bg-navy-800 text-slate-400 group-hover:text-slate-300'
                      }`}>
                        {item.badge}
                      </span>
                    )}
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>

        {/* User Card & Auth Actions */}
        <div className="p-3 border-t border-navy-800/80 bg-navy-950/70">
          {currentUser ? (
            <div className="flex items-center justify-between p-2 rounded-xl bg-navy-900 border border-navy-800/80">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-brand-blue to-purple-600 flex items-center justify-center font-bold text-xs text-white uppercase shrink-0">
                  {currentUser.full_name?.charAt(0) || currentUser.email?.charAt(0) || 'U'}
                </div>
                <div className="min-w-0">
                  <p className="text-xs font-bold text-white truncate leading-tight">
                    {currentUser.full_name || currentUser.email.split('@')[0]}
                  </p>
                  <div className="flex items-center gap-1.5 mt-0.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                    <span className="text-[10px] font-mono uppercase text-emerald-400">
                      {currentUser.plan_tier || 'FREE'} PLAN
                    </span>
                  </div>
                </div>
              </div>
              <button
                onClick={handleLogout}
                title="Sign out of account"
                className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <div className="space-y-2">
              <div className="px-2 py-1 flex items-center justify-between text-xs text-slate-400">
                <span>Guest Session</span>
                <span className="px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-400 text-[10px] font-semibold border border-amber-500/20">Read-Only</span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <NavLink
                  to="/login"
                  onClick={closeMobile}
                  className="flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-xl bg-brand-blue/15 hover:bg-brand-blue/25 border border-brand-blue/30 text-brand-cyan text-xs font-semibold transition"
                >
                  <LogIn className="w-3.5 h-3.5" /> Login
                </NavLink>
                <NavLink
                  to="/register"
                  onClick={closeMobile}
                  className="flex items-center justify-center px-3 py-1.5 rounded-xl bg-brand-blue hover:bg-blue-600 text-white text-xs font-semibold shadow-sm transition"
                >
                  Sign Up
                </NavLink>
              </div>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}
