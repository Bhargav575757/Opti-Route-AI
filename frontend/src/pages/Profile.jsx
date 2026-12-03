import React, { useEffect, useState } from 'react';
import DashboardLayout from '../components/layout/DashboardLayout';
import { authService } from '../services/authService';
import { 
  User, 
  Mail, 
  Key, 
  Shield, 
  Zap, 
  CreditCard, 
  Copy, 
  Check, 
  RefreshCw,
  ExternalLink
} from 'lucide-react';
import { NavLink } from 'react-router-dom';

export default function Profile() {
  const [user, setUser] = useState(null);
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    authService.getCurrentUser()
      .then(setUser)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const copyApiKey = () => {
    if (user?.api_key) {
      navigator.clipboard.writeText(user.api_key);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const getPlanBadge = (tier) => {
    switch (tier?.toLowerCase()) {
      case 'pro':
        return <span className="px-3 py-1 text-xs font-bold rounded-full bg-brand-blue/20 text-brand-cyan border border-brand-blue/40 uppercase">PRO PLAN</span>;
      case 'enterprise':
        return <span className="px-3 py-1 text-xs font-bold rounded-full bg-purple-500/20 text-purple-400 border border-purple-500/40 uppercase">ENTERPRISE SAAS</span>;
      default:
        return <span className="px-3 py-1 text-xs font-bold rounded-full bg-slate-800 text-slate-400 border border-slate-700 uppercase">DEVELOPER FREE</span>;
    }
  };

  return (
    <DashboardLayout 
      title="Developer Account &amp; Access Keys" 
      subtitle="Manage tenant credentials, API authentication keys, and subscription plan limits"
    >
      <div className="space-y-6 max-w-4xl mx-auto">
        {/* User Card */}
        <div className="bg-navy-900/80 backdrop-blur-xl border border-navy-800/80 rounded-2xl p-6 sm:p-8 space-y-6 shadow-xl">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-5 border-b border-navy-800/80 pb-6">
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-brand-blue to-brand-cyan flex items-center justify-center text-white text-2xl font-extrabold shadow-lg shadow-brand-blue/25 uppercase shrink-0">
                {user?.full_name ? user.full_name[0] : (user?.email ? user.email[0] : 'U')}
              </div>
              <div className="space-y-1">
                <div className="flex items-center gap-3">
                  <h2 className="text-xl font-bold text-white tracking-tight">{user?.full_name || 'OptiRoute Developer'}</h2>
                  {getPlanBadge(user?.plan_tier)}
                </div>
                <p className="text-xs text-slate-400 flex items-center gap-1.5 font-mono">
                  <Mail className="w-3.5 h-3.5 text-slate-500" />
                  {user?.email || 'user@example.com'}
                </p>
              </div>
            </div>

            <NavLink
              to="/subscription"
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-blue/15 hover:bg-brand-blue/25 border border-brand-blue/30 text-brand-cyan text-xs font-bold transition shadow-sm"
            >
              <CreditCard className="w-3.5 h-3.5" />
              <span>Change Subscription</span>
            </NavLink>
          </div>

          {/* API Access Key Card */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <label className="text-xs font-bold text-slate-300 uppercase tracking-wider flex items-center gap-2">
                <Key className="w-4 h-4 text-brand-cyan" />
                <span>Production REST API Key</span>
              </label>
              <span className="text-[11px] text-slate-500 font-mono">Bearer token for SDK / curl</span>
            </div>

            <div className="flex items-center gap-3">
              <div className="flex-1 bg-navy-950 border border-navy-800 rounded-xl px-4 py-2.5 font-mono text-xs text-brand-cyan truncate select-all">
                {user?.api_key || 'op_key_********************************'}
              </div>
              <button
                type="button"
                onClick={copyApiKey}
                className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-navy-800 hover:bg-navy-700 text-white text-xs font-bold transition shadow-sm"
              >
                {copied ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
                <span>{copied ? 'Copied!' : 'Copy Key'}</span>
              </button>
            </div>
            <p className="text-[11px] text-slate-400">
              Pass this key as an <code className="text-brand-cyan font-mono">Authorization: Bearer &lt;KEY&gt;</code> header in your client code.
            </p>
          </div>

          {/* Account Details Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-4 border-t border-navy-800/80 text-xs">
            <div className="p-4 rounded-xl bg-navy-950/80 border border-navy-800/80">
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Role Permission</span>
              <span className="text-sm font-bold text-white capitalize mt-0.5 block">{user?.role || 'user'}</span>
            </div>
            <div className="p-4 rounded-xl bg-navy-950/80 border border-navy-800/80">
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Account Status</span>
              <span className="text-sm font-bold text-emerald-400 mt-0.5 block flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-emerald-400" /> Active
              </span>
            </div>
            <div className="p-4 rounded-xl bg-navy-950/80 border border-navy-800/80">
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Tenant ID</span>
              <span className="text-sm font-bold text-slate-200 font-mono mt-0.5 block">tenant_{user?.id || '01'}</span>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
