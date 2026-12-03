import React, { useState, useMemo, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { authService } from '../services/authService';
import { 
  Zap, 
  User, 
  Mail, 
  Lock, 
  ArrowRight,
  AlertCircle,
  RefreshCw,
  Eye,
  EyeOff,
  Check,
  X
} from 'lucide-react';

// ── Validation helpers ────────────────────────────────────
const NAME_REGEX = /^[a-zA-Z\s'-]+$/;

const DISPOSABLE_DOMAINS = new Set([
  'tempmail.com', 'throwaway.email', 'guerrillamail.com',
  'mailinator.com', 'yopmail.com', '10minutemail.com',
  'trashmail.com', 'fakeinbox.com', 'sharklasers.com',
  'guerrillamailblock.com', 'grr.la', 'dispostable.com',
  'maildrop.cc', 'temp-mail.org'
]);

const COMMON_PASSWORDS = new Set([
  'password', '12345678', 'qwerty123', 'abc12345',
  'password1', 'iloveyou', 'admin123', 'welcome1',
  'letmein12', 'monkey123'
]);

function validateName(name) {
  const trimmed = name.trim();
  if (!trimmed) return '';
  if (trimmed.length < 2) return 'Name must be at least 2 characters';
  if (trimmed.length > 100) return 'Name must not exceed 100 characters';
  if (!NAME_REGEX.test(trimmed)) return 'Only letters, spaces, hyphens, and apostrophes allowed';
  if (![...trimmed].some(c => /[a-zA-Z]/.test(c))) return 'Name must contain at least one letter';
  return '';
}

function validateEmail(email) {
  if (!email) return '';
  const trimmed = email.trim().toLowerCase();
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(trimmed)) return 'Enter a valid email address';
  const domain = trimmed.split('@')[1];
  if (DISPOSABLE_DOMAINS.has(domain)) return 'Disposable email addresses are not allowed';
  return '';
}

function getPasswordChecks(password) {
  return [
    { label: 'At least 8 characters', met: password.length >= 8 },
    { label: 'One uppercase letter (A-Z)', met: /[A-Z]/.test(password) },
    { label: 'One lowercase letter (a-z)', met: /[a-z]/.test(password) },
    { label: 'One number (0-9)', met: /\d/.test(password) },
    { label: 'One special character (!@#$%...)', met: /[!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?~`]/.test(password) },
  ];
}

function getPasswordStrength(password) {
  if (!password) return { score: 0, label: '', color: '' };
  const checks = getPasswordChecks(password);
  const met = checks.filter(c => c.met).length;

  if (COMMON_PASSWORDS.has(password.toLowerCase())) {
    return { score: 1, label: 'Too common', color: 'bg-red-500' };
  }

  if (met <= 1) return { score: 1, label: 'Very weak', color: 'bg-red-500' };
  if (met === 2) return { score: 2, label: 'Weak', color: 'bg-orange-500' };
  if (met === 3) return { score: 3, label: 'Fair', color: 'bg-yellow-500' };
  if (met === 4) return { score: 4, label: 'Strong', color: 'bg-blue-500' };
  // All 5 met + length bonus
  if (password.length >= 12) return { score: 5, label: 'Very strong', color: 'bg-emerald-500' };
  return { score: 5, label: 'Strong', color: 'bg-emerald-500' };
}

// ── Component ─────────────────────────────────────────────
export default function Register() {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  // Track which fields user has interacted with (for showing errors only after blur)
  const [touched, setTouched] = useState({});
  const navigate = useNavigate();

  const handleBlur = useCallback((field) => {
    setTouched(prev => ({ ...prev, [field]: true }));
  }, []);

  // Live validation
  const nameError = useMemo(() => validateName(fullName), [fullName]);
  const emailError = useMemo(() => validateEmail(email), [email]);
  const passwordChecks = useMemo(() => getPasswordChecks(password), [password]);
  const passwordStrength = useMemo(() => getPasswordStrength(password), [password]);
  const allPasswordChecksMet = passwordChecks.every(c => c.met) && !COMMON_PASSWORDS.has(password.toLowerCase());

  const confirmError = useMemo(() => {
    if (!confirmPassword) return '';
    if (confirmPassword !== password) return 'Passwords do not match';
    return '';
  }, [password, confirmPassword]);

  const isFormValid = !nameError && !emailError && allPasswordChecksMet && !confirmError
    && fullName.trim() && email.trim() && password && confirmPassword;

  const handleRegister = async (e) => {
    e.preventDefault();
    // Mark all touched
    setTouched({ fullName: true, email: true, password: true, confirmPassword: true });
    if (!isFormValid) return;

    setLoading(true);
    setError(null);
    try {
      await authService.register({
        full_name: fullName.trim(),
        email: email.trim().toLowerCase(),
        password,
        confirm_password: confirmPassword,
      });
      navigate('/dashboard');
    } catch (err) {
      const detail = err.response?.data?.detail;
      // Pydantic returns array of errors
      if (Array.isArray(detail)) {
        setError(detail.map(d => d.msg).join('. '));
      } else {
        setError(detail || 'Registration failed. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-navy-950 flex flex-col justify-center items-center px-4 py-12 relative overflow-hidden selection:bg-brand-blue selection:text-white">
      {/* Background ambient glow */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[300px] bg-brand-blue/15 blur-[120px] rounded-full pointer-events-none" />

      {/* Auth Card */}
      <div className="w-full max-w-md space-y-6 bg-navy-900/85 backdrop-blur-2xl border border-navy-800/80 rounded-3xl p-8 sm:p-10 shadow-2xl relative z-10">
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-to-tr from-brand-blue to-brand-cyan shadow-lg shadow-brand-blue/25 hover:scale-105 transition-transform">
            <Zap className="w-6 h-6 text-white" />
          </Link>
          <h2 className="text-2xl font-extrabold text-white tracking-tight">Create Account</h2>
          <p className="text-xs text-slate-400">Start optimizing multi-LLM routing with OptiRoute AI</p>
        </div>

        {/* Error Notification */}
        {error && (
          <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-semibold flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleRegister} className="space-y-4" noValidate>
          {/* ── Full Name ────────────────────── */}
          <div>
            <label className="block text-xs font-bold text-slate-300 mb-1.5 uppercase tracking-wider">
              Full Name
            </label>
            <div className="relative">
              <User className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                onBlur={() => handleBlur('fullName')}
                placeholder="Alex Morgan"
                className={`w-full bg-navy-950/80 border rounded-xl pl-10 pr-4 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none transition-colors ${
                  touched.fullName && nameError
                    ? 'border-rose-500/70 focus:border-rose-500'
                    : touched.fullName && fullName.trim()
                    ? 'border-emerald-500/50 focus:border-emerald-500'
                    : 'border-navy-800 focus:border-brand-blue'
                }`}
              />
            </div>
            {touched.fullName && nameError && (
              <p className="mt-1.5 text-[11px] text-rose-400 flex items-center gap-1">
                <X className="w-3 h-3" /> {nameError}
              </p>
            )}
          </div>

          {/* ── Email ────────────────────────── */}
          <div>
            <label className="block text-xs font-bold text-slate-300 mb-1.5 uppercase tracking-wider">
              Email Address
            </label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                onBlur={() => handleBlur('email')}
                placeholder="name@company.com"
                className={`w-full bg-navy-950/80 border rounded-xl pl-10 pr-4 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none transition-colors ${
                  touched.email && emailError
                    ? 'border-rose-500/70 focus:border-rose-500'
                    : touched.email && email.trim() && !emailError
                    ? 'border-emerald-500/50 focus:border-emerald-500'
                    : 'border-navy-800 focus:border-brand-blue'
                }`}
              />
            </div>
            {touched.email && emailError && (
              <p className="mt-1.5 text-[11px] text-rose-400 flex items-center gap-1">
                <X className="w-3 h-3" /> {emailError}
              </p>
            )}
          </div>

          {/* ── Password ─────────────────────── */}
          <div>
            <label className="block text-xs font-bold text-slate-300 mb-1.5 uppercase tracking-wider">
              Password
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type={showPassword ? 'text' : 'password'}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                onBlur={() => handleBlur('password')}
                placeholder="Create a strong password"
                className={`w-full bg-navy-950/80 border rounded-xl pl-10 pr-10 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none transition-colors ${
                  touched.password && !allPasswordChecksMet && password
                    ? 'border-rose-500/70 focus:border-rose-500'
                    : touched.password && allPasswordChecksMet
                    ? 'border-emerald-500/50 focus:border-emerald-500'
                    : 'border-navy-800 focus:border-brand-blue'
                }`}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 transition-colors"
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>

            {/* Password Strength Bar */}
            {password && (
              <div className="mt-2 space-y-2">
                <div className="flex items-center gap-2">
                  <div className="flex-1 h-1.5 bg-navy-800 rounded-full overflow-hidden flex gap-0.5">
                    {[1, 2, 3, 4, 5].map((i) => (
                      <div
                        key={i}
                        className={`flex-1 rounded-full transition-all duration-300 ${
                          i <= passwordStrength.score ? passwordStrength.color : 'bg-navy-800'
                        }`}
                      />
                    ))}
                  </div>
                  <span className={`text-[10px] font-bold uppercase tracking-wider ${
                    passwordStrength.score <= 2 ? 'text-rose-400'
                    : passwordStrength.score === 3 ? 'text-yellow-400'
                    : 'text-emerald-400'
                  }`}>
                    {passwordStrength.label}
                  </span>
                </div>

                {/* Requirement Checklist */}
                <div className="grid grid-cols-1 gap-0.5">
                  {passwordChecks.map((check, idx) => (
                    <div key={idx} className="flex items-center gap-1.5">
                      {check.met ? (
                        <Check className="w-3 h-3 text-emerald-400" />
                      ) : (
                        <X className="w-3 h-3 text-slate-600" />
                      )}
                      <span className={`text-[10px] ${check.met ? 'text-emerald-400' : 'text-slate-500'}`}>
                        {check.label}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* ── Confirm Password ─────────────── */}
          <div>
            <label className="block text-xs font-bold text-slate-300 mb-1.5 uppercase tracking-wider">
              Confirm Password
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type={showConfirmPassword ? 'text' : 'password'}
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                onBlur={() => handleBlur('confirmPassword')}
                placeholder="Re-enter your password"
                className={`w-full bg-navy-950/80 border rounded-xl pl-10 pr-10 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none transition-colors ${
                  touched.confirmPassword && confirmError
                    ? 'border-rose-500/70 focus:border-rose-500'
                    : touched.confirmPassword && confirmPassword && !confirmError
                    ? 'border-emerald-500/50 focus:border-emerald-500'
                    : 'border-navy-800 focus:border-brand-blue'
                }`}
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 transition-colors"
              >
                {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
            {touched.confirmPassword && confirmError && (
              <p className="mt-1.5 text-[11px] text-rose-400 flex items-center gap-1">
                <X className="w-3 h-3" /> {confirmError}
              </p>
            )}
            {touched.confirmPassword && confirmPassword && !confirmError && (
              <p className="mt-1.5 text-[11px] text-emerald-400 flex items-center gap-1">
                <Check className="w-3 h-3" /> Passwords match
              </p>
            )}
          </div>

          {/* ── Submit Button ────────────────── */}
          <button
            type="submit"
            disabled={loading || !isFormValid}
            className={`w-full py-3 rounded-xl text-white font-bold text-xs shadow-lg transition flex items-center justify-center gap-2 mt-2 ${
              isFormValid
                ? 'bg-brand-blue hover:bg-blue-600 shadow-brand-blue/30'
                : 'bg-navy-800 cursor-not-allowed opacity-60'
            }`}
          >
            {loading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <ArrowRight className="w-3.5 h-3.5" />}
            <span>{loading ? 'Creating Account...' : 'Get Started Free'}</span>
          </button>
        </form>

        {/* Terms Notice (like Google) */}
        <p className="text-[10px] text-slate-500 text-center leading-relaxed">
          By creating an account, you agree to OptiRoute AI's{' '}
          <span className="text-brand-cyan cursor-pointer hover:underline">Terms of Service</span>{' '}
          and{' '}
          <span className="text-brand-cyan cursor-pointer hover:underline">Privacy Policy</span>.
        </p>

        {/* Footer Link */}
        <div className="pt-4 border-t border-navy-800/80 text-center text-xs text-slate-400">
          Already have an account?{' '}
          <Link to="/login" className="text-brand-cyan font-bold hover:underline">
            Sign in
          </Link>
        </div>
      </div>
    </div>
  );
}
