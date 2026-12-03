import React, { useEffect, useState } from 'react';
import DashboardLayout from '../components/layout/DashboardLayout';
import { subscriptionService } from '../services/subscriptionService';
import { authService } from '../services/authService';
import { formatDualCurrency, formatPricePair } from '../utils/currency';
import { 
  Check, 
  Zap, 
  Sparkles, 
  Shield, 
  ArrowRight, 
  RefreshCw,
  CheckCircle2
} from 'lucide-react';

export default function Subscription() {
  const [plans, setPlans] = useState([]);
  const [currentPlan, setCurrentPlan] = useState('free');
  const [upgrading, setUpgrading] = useState(null);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    Promise.all([
      subscriptionService.getPlans(),
      authService.getCurrentUser()
    ]).then(([pData, uData]) => {
      setPlans(pData);
      if (uData?.plan_tier) {
        setCurrentPlan(uData.plan_tier.toLowerCase());
      }
    }).catch(console.error);
  }, []);

  const handleUpgrade = async (planId) => {
    setUpgrading(planId);
    setMessage(null);
    try {
      const res = await subscriptionService.upgradePlan(planId);
      setCurrentPlan(planId.toLowerCase());
      setMessage(res.message);
    } catch (e) {
      console.error(e);
      setMessage(e.response?.data?.detail || "Upgrade request failed.");
    } finally {
      setUpgrading(null);
    }
  };

  return (
    <DashboardLayout 
      title="Subscription Tiers &amp; Pricing" 
      subtitle="Select the multi-LLM gateway plan tailored to your team's throughput volume"
    >
      <div className="space-y-8 max-w-6xl mx-auto">
        <div className="text-center max-w-2xl mx-auto space-y-3">
          <span className="px-3.5 py-1 rounded-full text-xs font-bold bg-brand-blue/15 text-brand-cyan border border-brand-blue/30 uppercase tracking-wider">
            Predictable Developer Pricing
          </span>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Cost-Aware Multi-LLM Plans
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Transparent token routing with native <strong className="text-white">INR (₹)</strong> currency support and zero hidden fees.
          </p>
        </div>

        {/* Feedback Message */}
        {message && (
          <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold text-center max-w-md mx-auto flex items-center justify-center gap-2 shadow-lg">
            <CheckCircle2 className="w-4 h-4" />
            <span>{message}</span>
          </div>
        )}

        {/* Pricing Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-2">
          {plans.map((plan) => {
            const isCurrent = currentPlan === plan.id.toLowerCase();
            const pricePair = formatPricePair(plan.price_inr || plan.price_usd);
            const isUpgrading = upgrading === plan.id;

            return (
              <div
                key={plan.id}
                className={`relative rounded-3xl p-6 sm:p-8 flex flex-col justify-between border backdrop-blur-xl transition-all duration-300 shadow-xl ${
                  plan.is_popular
                    ? 'bg-navy-900/95 border-brand-blue shadow-2xl shadow-brand-blue/15 scale-105 z-10'
                    : 'bg-navy-900/70 border-navy-800/80 hover:border-navy-700'
                }`}
              >
                {plan.is_popular && (
                  <div className="absolute -top-3.5 left-1/2 -translate-x-1/2 bg-gradient-to-r from-brand-blue to-brand-cyan text-white text-[10px] font-extrabold uppercase px-3 py-1 rounded-full shadow-lg shadow-brand-blue/30 tracking-wider">
                    MOST POPULAR
                  </div>
                )}

                <div className="space-y-6">
                  {/* Plan Name & Desc */}
                  <div>
                    <h3 className="text-xl font-bold text-white tracking-tight">{plan.name}</h3>
                    <p className="text-xs text-slate-400 mt-1">{plan.description}</p>
                  </div>

                  {/* Pricing Display */}
                  <div className="space-y-1">
                    <div className="flex items-baseline gap-1">
                      <span className="text-3xl sm:text-4xl font-extrabold text-white font-mono tracking-tight">
                        {pricePair.inr}
                      </span>
                      <span className="text-xs text-slate-400">/ month</span>
                    </div>
                    <div className="text-[11px] font-mono text-slate-500">
                      ~{pricePair.usd} / mo
                    </div>
                  </div>

                  {/* Features List */}
                  <div className="space-y-3 pt-2 border-t border-navy-800/80">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
                      Included Platform Features:
                    </span>
                    <ul className="space-y-2 text-xs text-slate-300">
                      {plan.features?.map((feat, idx) => (
                        <li key={idx} className="flex items-start gap-2.5">
                          <Check className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                          <span>{feat}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Plan Action Button */}
                <div className="pt-8">
                  {isCurrent ? (
                    <div className="w-full py-3 px-4 rounded-xl bg-navy-800 border border-navy-700 text-slate-300 font-bold text-xs text-center flex items-center justify-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      <span>Current Active Plan</span>
                    </div>
                  ) : (
                    <button
                      type="button"
                      disabled={isUpgrading}
                      onClick={() => handleUpgrade(plan.id)}
                      className={`w-full py-3 px-4 rounded-xl font-bold text-xs transition flex items-center justify-center gap-2 shadow-lg ${
                        plan.is_popular
                          ? 'bg-brand-blue hover:bg-blue-600 text-white shadow-brand-blue/30'
                          : 'bg-navy-800 hover:bg-navy-700 border border-navy-700 text-white'
                      }`}
                    >
                      {isUpgrading ? (
                        <>
                          <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                          <span>Upgrading...</span>
                        </>
                      ) : (
                        <>
                          <span>Select {plan.name}</span>
                          <ArrowRight className="w-3.5 h-3.5" />
                        </>
                      )}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </DashboardLayout>
  );
}
