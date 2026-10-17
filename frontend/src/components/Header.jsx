import React, { useState, useEffect } from 'react';
import { Menu, Globe, Laptop, Clock } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

export default function Header({ currentPage, toggleSidebar }) {
  const { user } = useAuth();
  const [timeStr, setTimeStr] = useState('');

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      setTimeStr(now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }));
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  const titles = {
    dashboard: 'Executive Dashboard & Real-Time KPIs',
    products: 'Product Catalog & Pricing Management',
    inventory: 'Inventory Tracking & Movement Ledger',
    pos: 'Point of Sale (POS) Cashier Register',
    scanner: 'AI Shelf Vision Scanner (YOLOv8)',
    reports: 'Sales Reports & Financial Analytics',
    account: 'Account Profile & Staff Management',
  };

  const isPublicHost = window.location.protocol === 'https:' || !window.location.hostname.includes('localhost');

  return (
    <header className="top-header">
      <div className="header-title-wrap">
        <button
          onClick={toggleSidebar}
          className="btn btn-outline btn-sm"
          style={{ display: window.innerWidth <= 900 ? 'inline-flex' : 'none' }}
        >
          <Menu size={18} />
        </button>
        <h1 className="header-title">{titles[currentPage] || 'StockGuard AI'}</h1>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
          <Clock size={14} />
          <span style={{ fontFamily: 'var(--font-mono)' }}>{timeStr}</span>
        </div>

        {isPublicHost ? (
          <span className="pill-tag pill-success">
            <Globe size={12} />
            <span>Public HTTPS Live</span>
          </span>
        ) : (
          <span className="pill-tag pill-info">
            <Laptop size={12} />
            <span>Local Workstation</span>
          </span>
        )}
      </div>
    </header>
  );
}
