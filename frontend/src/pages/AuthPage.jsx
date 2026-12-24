import React, { useState } from 'react';
import { Shield, Lock, Mail, User, KeyRound, AlertCircle, CheckCircle, ArrowRight, RefreshCw } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { api } from '../services/api';

export default function AuthPage() {
  const { setupRequired, login, setupAdmin, registerStaff } = useAuth();

  const [activeTab, setActiveTab] = useState(setupRequired ? 'setup' : 'login');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Login form state
  const [loginIdent, setLoginIdent] = useState('');
  const [loginPassword, setLoginPassword] = useState('');

  // Registration form state
  const [regFullName, setRegFullName] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [regPassword, setRegPassword] = useState('');
  const [regConfirmPassword, setRegConfirmPassword] = useState('');

  // Admin Setup state
  const [adminFullName, setAdminFullName] = useState('');
  const [adminEmail, setAdminEmail] = useState('');
  const [adminPassword, setAdminPassword] = useState('');
  const [adminConfirmPassword, setAdminConfirmPassword] = useState('');
  const [adminToken, setAdminToken] = useState('');

  // Forgot Password state
  const [showForgot, setShowForgot] = useState(false);
  const [forgotIdent, setForgotIdent] = useState('');
  const [forgotStep, setForgotStep] = useState(1); // 1: request code, 2: submit code & new password
  const [resetCode, setResetCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [codePreview, setCodePreview] = useState(null);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    const ident = (loginIdent || '').trim();
    if (!ident) {
      setError('Please enter your email or username.');
      return;
    }
    if (!loginPassword) {
      setError('Please enter your password.');
      return;
    }

    setLoading(true);
    try {
      await login(ident, loginPassword);
    } catch (err) {
      if (err.status === 500) {
        setError('The server encountered an internal error. Please try again shortly or contact support.');
      } else {
        setError(err.message || 'Login failed. Please verify credentials.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);
    try {
      await registerStaff({
        full_name: regFullName,
        email: regEmail,
        password: regPassword,
        confirm_password: regConfirmPassword,
      });
      setSuccess('Account created successfully! You can now log in.');
      setActiveTab('login');
      setLoginIdent(regEmail);
    } catch (err) {
      setError(err.message || 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleAdminSetup = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);
    try {
      await setupAdmin({
        full_name: adminFullName,
        email: adminEmail,
        password: adminPassword,
        confirm_password: adminConfirmPassword,
        setup_token: adminToken || undefined,
      });
      setSuccess('Primary administrator created! Please log in.');
      setActiveTab('login');
      setLoginIdent(adminEmail);
    } catch (err) {
      setError(err.message || 'Admin setup failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleRequestResetCode = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);
    try {
      const res = await api.auth.forgotPassword({ email_or_username: forgotIdent });
      setSuccess(res.message);
      if (res.code_preview) {
        setCodePreview(res.code_preview);
      }
      setForgotStep(2);
    } catch (err) {
      setError(err.message || 'Failed to request reset code.');
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmReset = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);
    try {
      const res = await api.auth.resetPassword({
        email_or_username: forgotIdent,
        reset_code: resetCode,
        new_password: newPassword,
        confirm_password: confirmNewPassword,
      });
      setSuccess(res.message);
      setShowForgot(false);
      setForgotStep(1);
      setActiveTab('login');
      setLoginIdent(forgotIdent);
    } catch (err) {
      setError(err.message || 'Password reset failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '24px',
      position: 'relative'
    }}>
      <div style={{
        maxWidth: '520px',
        width: '100%',
        background: 'rgba(15, 23, 42, 0.85)',
        backdropFilter: 'blur(20px)',
        border: '1px solid rgba(255, 255, 255, 0.1)',
        borderRadius: 'var(--radius-xl)',
        padding: '36px',
        boxShadow: 'var(--shadow-lg)'
      }}>
        {/* Brand Header */}
        <div style={{ textAlign: 'center', marginBottom: '28px' }}>
          <div style={{
            display: 'inline-flex',
            padding: '12px',
            borderRadius: '16px',
            background: 'linear-gradient(135deg, rgba(56, 189, 248, 0.2), rgba(129, 140, 248, 0.2))',
            border: '1px solid rgba(56, 189, 248, 0.4)',
            fontSize: '2.4rem',
            marginBottom: '12px'
          }}>
            🛡️
          </div>
          <h1 style={{
            fontSize: '1.8rem',
            fontWeight: 800,
            background: 'linear-gradient(90deg, #38bdf8, #818cf8)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            letterSpacing: '-0.02em'
          }}>
            StockGuard AI
          </h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', marginTop: '4px' }}>
            {setupRequired
              ? 'Initial Administrator Setup'
              : 'Intelligent Retail POS & AI Shelf Vision'}
          </p>
        </div>

        {/* Status Alerts */}
        {error && (
          <div style={{
            background: 'rgba(244, 63, 94, 0.15)',
            border: '1px solid rgba(244, 63, 94, 0.35)',
            color: 'var(--accent-rose)',
            padding: '12px 14px',
            borderRadius: 'var(--radius-md)',
            marginBottom: '18px',
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            fontSize: '0.86rem'
          }}>
            <AlertCircle size={18} />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div style={{
            background: 'rgba(16, 185, 129, 0.15)',
            border: '1px solid rgba(16, 185, 129, 0.35)',
            color: 'var(--accent-emerald)',
            padding: '12px 14px',
            borderRadius: 'var(--radius-md)',
            marginBottom: '18px',
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            fontSize: '0.86rem'
          }}>
            <CheckCircle size={18} />
            <span>{success}</span>
          </div>
        )}

        {/* FIRST ADMIN SETUP FORM */}
        {setupRequired ? (
          <div>
            <div style={{
              background: 'rgba(56, 189, 248, 0.1)',
              border: '1px solid rgba(56, 189, 248, 0.25)',
              borderRadius: 'var(--radius-md)',
              padding: '12px 14px',
              fontSize: '0.84rem',
              color: 'var(--text-main)',
              marginBottom: '20px'
            }}>
              No administrator detected. Initialize your primary store administrator to lock public system configuration.
            </div>

            <form onSubmit={handleAdminSetup}>
              <div className="form-group">
                <label className="form-label">Administrator Full Name</label>
                <input
                  type="text"
                  required
                  className="form-control"
                  placeholder="e.g. Alex Morgan"
                  value={adminFullName}
                  onChange={(e) => setAdminFullName(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Administrator Work Email</label>
                <input
                  type="email"
                  required
                  className="form-control"
                  placeholder="admin@yourshop.com"
                  value={adminEmail}
                  onChange={(e) => setAdminEmail(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Password (Min 6 characters)</label>
                <input
                  type="password"
                  required
                  className="form-control"
                  placeholder="••••••••"
                  value={adminPassword}
                  onChange={(e) => setAdminPassword(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Confirm Password</label>
                <input
                  type="password"
                  required
                  className="form-control"
                  placeholder="••••••••"
                  value={adminConfirmPassword}
                  onChange={(e) => setAdminConfirmPassword(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Admin Setup Token (Optional)</label>
                <input
                  type="password"
                  className="form-control"
                  placeholder="Required only if ADMIN_SETUP_TOKEN is configured"
                  value={adminToken}
                  onChange={(e) => setAdminToken(e.target.value)}
                />
              </div>

              <button type="submit" disabled={loading} className="btn btn-primary btn-block" style={{ marginTop: '20px' }}>
                {loading ? <RefreshCw className="animate-spin" size={18} /> : <Shield size={18} />}
                <span>Create Administrator Account</span>
              </button>
            </form>
          </div>
        ) : showForgot ? (
          /* FORGOT PASSWORD FORM */
          <div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 800 }}>Account Recovery</h3>
              <button
                type="button"
                onClick={() => { setShowForgot(false); setForgotStep(1); }}
                className="btn btn-outline btn-sm"
              >
                Back to Login
              </button>
            </div>

            {forgotStep === 1 ? (
              <form onSubmit={handleRequestResetCode}>
                <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '16px' }}>
                  Enter your registered work email or username to generate a secure 15-minute verification code.
                </p>

                <div className="form-group">
                  <label className="form-label">Registered Email or Username</label>
                  <input
                    type="text"
                    required
                    className="form-control"
                    placeholder="name@store.com or username"
                    value={forgotIdent}
                    onChange={(e) => setForgotIdent(e.target.value)}
                  />
                </div>

                <button type="submit" disabled={loading} className="btn btn-primary btn-block">
                  {loading ? 'Sending code...' : 'Generate 15-Minute Reset Code'}
                </button>
              </form>
            ) : (
              <form onSubmit={handleConfirmReset}>
                {codePreview && (
                  <div style={{
                    background: 'rgba(245, 158, 11, 0.15)',
                    border: '1px solid rgba(245, 158, 11, 0.35)',
                    color: 'var(--accent-amber)',
                    padding: '10px 14px',
                    borderRadius: 'var(--radius-md)',
                    fontSize: '0.84rem',
                    marginBottom: '16px'
                  }}>
                    <strong>Local Dev Mode Code:</strong> <code>{codePreview}</code>
                  </div>
                )}

                <div className="form-group">
                  <label className="form-label">6-Digit Verification Code</label>
                  <input
                    type="text"
                    maxLength={6}
                    required
                    className="form-control"
                    placeholder="e.g. 583921"
                    value={resetCode}
                    onChange={(e) => setResetCode(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">New Password (Min 6 characters)</label>
                  <input
                    type="password"
                    required
                    className="form-control"
                    placeholder="••••••••"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Confirm New Password</label>
                  <input
                    type="password"
                    required
                    className="form-control"
                    placeholder="••••••••"
                    value={confirmNewPassword}
                    onChange={(e) => setConfirmNewPassword(e.target.value)}
                  />
                </div>

                <button type="submit" disabled={loading} className="btn btn-success btn-block">
                  {loading ? 'Updating password...' : 'Update Password & Enable Login'}
                </button>
              </form>
            )}
          </div>
        ) : (
          /* STANDARD LOGIN & REGISTRATION TABS */
          <div>
            <div style={{
              display: 'flex',
              background: 'rgba(30, 41, 59, 0.5)',
              borderRadius: 'var(--radius-md)',
              padding: '4px',
              marginBottom: '24px'
            }}>
              <button
                type="button"
                onClick={() => { setActiveTab('login'); setError(''); setSuccess(''); }}
                style={{
                  flex: 1,
                  padding: '9px 0',
                  borderRadius: 'var(--radius-sm)',
                  border: 'none',
                  background: activeTab === 'login' ? 'var(--bg-tertiary)' : 'transparent',
                  color: activeTab === 'login' ? '#ffffff' : 'var(--text-muted)',
                  fontWeight: 700,
                  fontSize: '0.88rem',
                  cursor: 'pointer',
                  transition: 'all 0.2s ease'
                }}
              >
                Store Login
              </button>
              <button
                type="button"
                onClick={() => { setActiveTab('register'); setError(''); setSuccess(''); }}
                style={{
                  flex: 1,
                  padding: '9px 0',
                  borderRadius: 'var(--radius-sm)',
                  border: 'none',
                  background: activeTab === 'register' ? 'var(--bg-tertiary)' : 'transparent',
                  color: activeTab === 'register' ? '#ffffff' : 'var(--text-muted)',
                  fontWeight: 700,
                  fontSize: '0.88rem',
                  cursor: 'pointer',
                  transition: 'all 0.2s ease'
                }}
              >
                Register Staff
              </button>
            </div>

            {activeTab === 'login' ? (
              <form onSubmit={handleLogin}>
                <div className="form-group">
                  <label className="form-label">Email or Username</label>
                  <input
                    type="text"
                    required
                    className="form-control"
                    placeholder="cashier@store.com or admin"
                    value={loginIdent}
                    onChange={(e) => setLoginIdent(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <label className="form-label">Password</label>
                    <button
                      type="button"
                      onClick={() => setShowForgot(true)}
                      style={{
                        background: 'none',
                        border: 'none',
                        color: 'var(--accent-cyan)',
                        fontSize: '0.78rem',
                        cursor: 'pointer',
                        padding: 0,
                        marginBottom: '6px'
                      }}
                    >
                      Forgot Password?
                    </button>
                  </div>
                  <input
                    type="password"
                    required
                    className="form-control"
                    placeholder="••••••••"
                    value={loginPassword}
                    onChange={(e) => setLoginPassword(e.target.value)}
                  />
                </div>

                <button type="submit" disabled={loading} className="btn btn-primary btn-block" style={{ marginTop: '20px' }}>
                  {loading ? 'Authenticating...' : 'Sign In to Store'}
                  <ArrowRight size={16} />
                </button>
              </form>
            ) : (
              <form onSubmit={handleRegister}>
                <div className="form-group">
                  <label className="form-label">Full Name</label>
                  <input
                    type="text"
                    required
                    className="form-control"
                    placeholder="e.g. Emily Davis"
                    value={regFullName}
                    onChange={(e) => setRegFullName(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Work Email</label>
                  <input
                    type="email"
                    required
                    className="form-control"
                    placeholder="emily@store.com"
                    value={regEmail}
                    onChange={(e) => setRegEmail(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Password (Min 6 characters)</label>
                  <input
                    type="password"
                    required
                    className="form-control"
                    placeholder="••••••••"
                    value={regPassword}
                    onChange={(e) => setRegPassword(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Confirm Password</label>
                  <input
                    type="password"
                    required
                    className="form-control"
                    placeholder="••••••••"
                    value={regConfirmPassword}
                    onChange={(e) => setRegConfirmPassword(e.target.value)}
                  />
                </div>

                <p style={{ fontSize: '0.75rem', color: 'var(--text-dim)', margin: '12px 0' }}>
                  🔒 Self-registration assigns the verified Staff role. Administrative privileges must be assigned by a store administrator.
                </p>

                <button type="submit" disabled={loading} className="btn btn-success btn-block">
                  {loading ? 'Creating account...' : 'Complete Staff Registration'}
                </button>
              </form>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
