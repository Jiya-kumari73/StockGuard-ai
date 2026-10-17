import { useState, useEffect, createContext, useContext } from 'react';
import { api } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('stockguard_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('stockguard_token') || null);
  const [loading, setLoading] = useState(true);
  const [setupRequired, setSetupRequired] = useState(false);

  useEffect(() => {
    const handleLogout = () => {
      setUser(null);
      setToken(null);
    };
    window.addEventListener('auth_logout', handleLogout);
    return () => window.removeEventListener('auth_logout', handleLogout);
  }, []);

  useEffect(() => {
    async function initAuth() {
      try {
        const status = await api.auth.getStatus();
        setSetupRequired(status.setup_required);

        if (token) {
          try {
            const me = await api.auth.getMe();
            setUser(me);
            localStorage.setItem('stockguard_user', JSON.stringify(me));
          } catch (e) {
            // Token invalid or expired
            setUser(null);
            setToken(null);
            localStorage.removeItem('stockguard_token');
            localStorage.removeItem('stockguard_user');
          }
        }
      } catch (err) {
        console.error('Failed to initialize auth status:', err);
      } finally {
        setLoading(false);
      }
    }
    initAuth();
  }, [token]);

  const login = async (usernameOrEmail, password) => {
    const res = await api.auth.login({ username_or_email: usernameOrEmail, password });
    setToken(res.access_token);
    setUser(res.user);
    localStorage.setItem('stockguard_token', res.access_token);
    localStorage.setItem('stockguard_user', JSON.stringify(res.user));
    return res.user;
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('stockguard_token');
    localStorage.removeItem('stockguard_user');
  };

  const setupAdmin = async (data) => {
    const createdUser = await api.auth.setupAdmin(data);
    setSetupRequired(false);
    return createdUser;
  };

  const registerStaff = async (data) => {
    return await api.auth.register(data);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!user && !!token,
        loading,
        setupRequired,
        login,
        logout,
        setupAdmin,
        registerStaff,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
