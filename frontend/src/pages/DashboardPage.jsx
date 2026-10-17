import React, { useState, useEffect } from 'react';
import {
  DollarSign,
  Package,
  AlertTriangle,
  TrendingUp,
  ShoppingCart,
  Users,
  CreditCard,
  Layers,
  ArrowUpRight,
  RefreshCw,
  PlusCircle
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export default function DashboardPage({ navigateTo }) {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [summary, setSummary] = useState(null);
  const [lowStockProducts, setLowStockProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const [sumData, lowStockData] = await Promise.all([
        api.reports.getSummary(),
        api.products.list({ low_stock_only: true })
      ]);
      setSummary(sumData);
      setLowStockProducts(lowStockData);
    } catch (err) {
      setError(err.message || 'Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '60px 0' }}>
        <RefreshCw size={36} className="animate-spin" style={{ color: 'var(--accent-cyan)', margin: '0 auto 16px' }} />
        <p style={{ color: 'var(--text-muted)' }}>Loading real-time store metrics...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card" style={{ borderColor: 'var(--accent-rose)' }}>
        <p style={{ color: 'var(--accent-rose)' }}>⚠️ {error}</p>
        <button onClick={loadData} className="btn btn-outline btn-sm" style={{ marginTop: '12px' }}>
          Retry
        </button>
      </div>
    );
  }

  return (
    <div>
      {/* Brand Banner */}
      <div className="brand-banner">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
          <div>
            <div className="brand-banner-title">
              <span>🛡️ StockGuard AI</span>
              <span className="pill-tag pill-info">Store Management</span>
              <span className="pill-tag pill-success">v2.0 Active</span>
            </div>
            <p className="brand-banner-sub">
              Integrated Inventory Valuation, Multi-Product Point of Sale, YOLOv8 Shelf Vision Audits & Financial Analytics.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '10px' }}>
            <button onClick={() => navigateTo('pos')} className="btn btn-primary">
              <ShoppingCart size={16} />
              <span>Launch POS Checkout</span>
            </button>
            <button onClick={loadData} className="btn btn-outline">
              <RefreshCw size={16} />
            </button>
          </div>
        </div>
      </div>

      {/* KPI Stats Grid */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-card-header">
            <span className="stat-card-title">Total Catalog Products</span>
            <div className="stat-card-icon" style={{ color: 'var(--accent-cyan)' }}>
              <Package size={20} />
            </div>
          </div>
          <div className="stat-card-value">{summary?.total_products || 0}</div>
          <div className="stat-card-sub">{summary?.total_units || 0} Total physical units across aisles</div>
        </div>

        <div className="stat-card">
          <div className="stat-card-header">
            <span className="stat-card-title">Inventory Valuation</span>
            <div className="stat-card-icon" style={{ color: 'var(--accent-indigo)' }}>
              <DollarSign size={20} />
            </div>
          </div>
          <div className="stat-card-value">${(summary?.total_inv_value || 0).toFixed(2)}</div>
          <div className="stat-card-sub">Est. Gross Margin: ${(summary?.estimated_profit || 0).toFixed(2)}</div>
        </div>

        <div className="stat-card">
          <div className="stat-card-header">
            <span className="stat-card-title">Total Store Revenue</span>
            <div className="stat-card-icon" style={{ color: 'var(--accent-emerald)' }}>
              <TrendingUp size={20} />
            </div>
          </div>
          <div className="stat-card-value">${(summary?.total_revenue || 0).toFixed(2)}</div>
          <div className="stat-card-sub">{summary?.total_sales_count || 0} Recorded transactions</div>
        </div>

        <div className="stat-card">
          <div className="stat-card-header">
            <span className="stat-card-title">Low Stock Alerts</span>
            <div className="stat-card-icon" style={{ color: 'var(--accent-rose)' }}>
              <AlertTriangle size={20} />
            </div>
          </div>
          <div className="stat-card-value" style={{ color: summary?.low_stock_count > 0 ? 'var(--accent-rose)' : 'var(--text-main)' }}>
            {summary?.low_stock_count || 0}
          </div>
          <div className="stat-card-sub">Items requiring shelf replenishment</div>
        </div>
      </div>

      {/* Two-Column Layout */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '24px' }}>
        {/* Category Breakdown Card */}
        <div className="card">
          <div className="card-title">
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Layers size={18} style={{ color: 'var(--accent-cyan)' }} />
              <span>Category Stock Distribution</span>
            </div>
            <button onClick={() => navigateTo('products')} className="btn btn-outline btn-sm">
              View Catalog
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {summary?.category_counts && Object.entries(summary.category_counts).map(([cat, qty]) => {
              const maxQty = Math.max(...Object.values(summary.category_counts), 1);
              const pct = Math.round((qty / (summary.total_units || 1)) * 100);
              return (
                <div key={cat} style={{ background: 'rgba(30, 41, 59, 0.4)', padding: '12px 14px', borderRadius: 'var(--radius-md)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.85rem' }}>
                    <span style={{ fontWeight: 700 }}>{cat}</span>
                    <span style={{ color: 'var(--accent-cyan)', fontWeight: 800 }}>{qty} units ({pct}%)</span>
                  </div>
                  <div style={{ height: '6px', background: 'rgba(255, 255, 255, 0.1)', borderRadius: '999px', overflow: 'hidden' }}>
                    <div style={{ width: `${(qty / maxQty) * 100}%`, height: '100%', background: 'linear-gradient(90deg, #38bdf8, #818cf8)', borderRadius: '999px' }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Payment Methods & Recent Transactions */}
        <div className="card">
          <div className="card-title">
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <CreditCard size={18} style={{ color: 'var(--accent-emerald)' }} />
              <span>Sales by Payment Tender</span>
            </div>
            <button onClick={() => navigateTo('reports')} className="btn btn-outline btn-sm">
              All Reports
            </button>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: '12px', marginBottom: '20px' }}>
            {summary?.payment_method_totals && Object.entries(summary.payment_method_totals).map(([method, total]) => (
              <div key={method} style={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid var(--border-color)', padding: '12px', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
                <div style={{ fontSize: '0.72rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 700 }}>{method}</div>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--accent-emerald)', marginTop: '4px' }}>${total.toFixed(2)}</div>
              </div>
            ))}
          </div>

          <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '10px' }}>
            Recent Transactions
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {summary?.recent_sales?.map((sale) => (
              <div key={sale.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 12px', background: 'rgba(30, 41, 59, 0.3)', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
                <div>
                  <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>{sale.receipt_no}</div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--text-dim)' }}>
                    {sale.customer_name} • Cashier: @{sale.cashier_username}
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontWeight: 800, color: 'var(--accent-emerald)' }}>${sale.total_amount.toFixed(2)}</div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-dim)' }}>{sale.payment_method}</div>
                </div>
              </div>
            ))}
            {(!summary?.recent_sales || summary.recent_sales.length === 0) && (
              <div style={{ color: 'var(--text-dim)', fontSize: '0.84rem', textAlign: 'center', padding: '14px 0' }}>
                No sales recorded yet. Use the POS to register transactions.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Low Stock Warning Table */}
      {lowStockProducts.length > 0 && (
        <div className="card" style={{ marginTop: '24px', borderColor: 'rgba(244, 63, 94, 0.3)' }}>
          <div className="card-title">
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--accent-rose)' }}>
              <AlertTriangle size={20} />
              <span>Low-Stock Inventory Warnings ({lowStockProducts.length})</span>
            </div>
            <button onClick={() => navigateTo('inventory')} className="btn btn-outline btn-sm">
              Open Inventory Ledger
            </button>
          </div>

          <div className="table-responsive">
            <table className="custom-table">
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Product</th>
                  <th>Category</th>
                  <th>Current Stock</th>
                  <th>Threshold</th>
                  <th>Unit Price</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {lowStockProducts.map((p) => (
                  <tr key={p.id}>
                    <td><code>{p.sku}</code></td>
                    <td style={{ fontWeight: 700 }}>{p.name}</td>
                    <td>{p.category}</td>
                    <td style={{ fontWeight: 800, color: 'var(--accent-rose)' }}>{p.quantity} units</td>
                    <td>{p.min_stock_level} units</td>
                    <td>${p.selling_price.toFixed(2)}</td>
                    <td>
                      <span className="pill-tag pill-danger">Low Stock Alert</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
