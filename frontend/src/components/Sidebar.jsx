import React from 'react';
import {
  LayoutDashboard,
  Package,
  ClipboardList,
  ShoppingCart,
  Camera,
  FileBarChart,
  UserCheck,
  LogOut,
  ShieldCheck,
  Sparkles
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

export default function Sidebar({ currentPage, setCurrentPage, isOpen, setIsOpen }) {
  const { user, logout } = useAuth();

  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'products', label: 'Products', icon: Package },
    { id: 'inventory', label: 'Inventory & Stock', icon: ClipboardList },
    { id: 'pos', label: 'Sales & POS', icon: ShoppingCart },
    { id: 'scanner', label: 'Shelf Vision AI', icon: Camera, badge: 'YOLOv8' },
    { id: 'reports', label: 'Reports & CSV', icon: FileBarChart },
    { id: 'account', label: 'Account & Staff', icon: UserCheck },
  ];

  const handleNavClick = (id) => {
    setCurrentPage(id);
    if (window.innerWidth <= 900 && setIsOpen) {
      setIsOpen(false);
    }
  };

  return (
    <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
      <div className="sidebar-logo">
        <div className="sidebar-logo-icon">
          🛡️
        </div>
        <div>
          <div className="sidebar-logo-title">StockGuard AI</div>
          <div className="sidebar-logo-subtitle">Intelligent Retail</div>
        </div>
      </div>

      {user && (
        <div className="user-badge">
          <div className="user-badge-name">{user.full_name}</div>
          <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
            <span style={{ fontSize: '0.75rem', color: 'var(--accent-cyan)' }}>@{user.username}</span>
            <span className={`user-badge-role ${user.role === 'admin' ? 'role-admin' : 'role-staff'}`}>
              {user.role}
            </span>
          </div>
        </div>
      )}

      <nav className="nav-menu">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentPage === item.id;
          return (
            <button
              key={item.id}
              onClick={() => handleNavClick(item.id)}
              className={`nav-item ${isActive ? 'active' : ''}`}
            >
              <Icon size={18} />
              <span style={{ flex: 1, textAlign: 'left' }}>{item.label}</span>
              {item.badge && (
                <span style={{
                  fontSize: '0.62rem',
                  fontWeight: 800,
                  background: 'rgba(56, 189, 248, 0.2)',
                  color: 'var(--accent-cyan)',
                  padding: '1px 6px',
                  borderRadius: '4px',
                  border: '1px solid rgba(56, 189, 248, 0.3)'
                }}>
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <button onClick={logout} className="btn btn-outline btn-block" style={{ marginBottom: '14px' }}>
          <LogOut size={16} />
          <span>Log Out</span>
        </button>
        <div style={{ fontSize: '0.72rem', color: 'var(--text-dim)', textAlign: 'center' }}>
          StockGuard AI v2.0 Enterprise<br />
          React + FastAPI + YOLOv8
        </div>
      </div>
    </aside>
  );
}
