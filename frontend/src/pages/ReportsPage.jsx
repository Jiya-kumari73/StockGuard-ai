import React, { useState, useEffect } from 'react';
import {
  FileBarChart,
  Download,
  Filter,
  DollarSign,
  TrendingUp,
  Receipt,
  Eye,
  RefreshCw,
  X
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export default function ReportsPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [sales, setSales] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Filters
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('All');
  const [cashier, setCashier] = useState('');

  // Receipt modal
  const [selectedReceipt, setSelectedReceipt] = useState(null);
  const [receiptLoading, setReceiptLoading] = useState(false);

  const loadSales = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.reports.getSales({
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        payment_method: paymentMethod,
        cashier: cashier || undefined,
      });
      setSales(data);
    } catch (err) {
      setError(err.message || 'Failed to load sales report');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSales();
  }, [paymentMethod]);

  const handleFilterSubmit = (e) => {
    e.preventDefault();
    loadSales();
  };

  const handleExportSales = async () => {
    try {
      const blob = await api.reports.exportSales();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `sales_report_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (err) {
      alert(`Export failed: ${err.message}`);
    }
  };

  const viewReceipt = async (saleId) => {
    setReceiptLoading(true);
    try {
      const rcp = await api.billing.getReceipt(saleId);
      setSelectedReceipt(rcp);
    } catch (err) {
      alert(`Failed to load receipt: ${err.message}`);
    } finally {
      setReceiptLoading(false);
    }
  };

  // Metrics calculation
  const totalRevenue = sales.reduce((acc, s) => acc + s.total_amount, 0);
  const totalProfit = sales.reduce((acc, s) => acc + s.profit, 0);
  const avgTicket = sales.length > 0 ? totalRevenue / sales.length : 0;

  return (
    <div>
      {/* Financial Overview Cards */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-card-header">
            <span className="stat-card-title">Filtered Revenue</span>
            <div className="stat-card-icon" style={{ color: 'var(--accent-emerald)' }}>
              <DollarSign size={20} />
            </div>
          </div>
          <div className="stat-card-value">${totalRevenue.toFixed(2)}</div>
          <div className="stat-card-sub">Gross sales total for current filters</div>
        </div>

        <div className="stat-card">
          <div className="stat-card-header">
            <span className="stat-card-title">Realized Gross Profit</span>
            <div className="stat-card-icon" style={{ color: 'var(--accent-cyan)' }}>
              <TrendingUp size={20} />
            </div>
          </div>
          <div className="stat-card-value">${totalProfit.toFixed(2)}</div>
          <div className="stat-card-sub">Net revenue minus wholesale cost</div>
        </div>

        <div className="stat-card">
          <div className="stat-card-header">
            <span className="stat-card-title">Transactions Count</span>
            <div className="stat-card-icon" style={{ color: 'var(--accent-indigo)' }}>
              <Receipt size={20} />
            </div>
          </div>
          <div className="stat-card-value">{sales.length}</div>
          <div className="stat-card-sub">Average Ticket: ${avgTicket.toFixed(2)}</div>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="card" style={{ padding: '16px 20px', marginBottom: '20px' }}>
        <form onSubmit={handleFilterSubmit} style={{ display: 'flex', gap: '12px', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div>
            <label className="form-label">Start Date</label>
            <input
              type="date"
              className="form-control"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
            />
          </div>

          <div>
            <label className="form-label">End Date</label>
            <input
              type="date"
              className="form-control"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
            />
          </div>

          <div>
            <label className="form-label">Payment Method</label>
            <select
              className="form-control"
              value={paymentMethod}
              onChange={(e) => setPaymentMethod(e.target.value)}
            >
              <option value="All">All Tenders</option>
              <option value="Cash">Cash</option>
              <option value="Card">Card</option>
              <option value="UPI">UPI</option>
              <option value="Credit">Store Credit</option>
            </select>
          </div>

          {isAdmin && (
            <div>
              <label className="form-label">Cashier Username</label>
              <input
                type="text"
                placeholder="Filter by cashier..."
                className="form-control"
                value={cashier}
                onChange={(e) => setCashier(e.target.value)}
              />
            </div>
          )}

          <div style={{ display: 'flex', gap: '8px' }}>
            <button type="submit" className="btn btn-primary btn-sm">
              <Filter size={14} />
              <span>Apply Filters</span>
            </button>
            <button
              type="button"
              onClick={() => { setStartDate(''); setEndDate(''); setPaymentMethod('All'); setCashier(''); }}
              className="btn btn-outline btn-sm"
            >
              Reset
            </button>
            <button
              type="button"
              onClick={handleExportSales}
              className="btn btn-outline btn-sm"
            >
              <Download size={14} />
              <span>Export CSV</span>
            </button>
          </div>
        </form>
      </div>

      {/* Sales Table */}
      <div className="card">
        {loading ? (
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <RefreshCw size={30} className="animate-spin" style={{ color: 'var(--accent-cyan)', margin: '0 auto 12px' }} />
            <p style={{ color: 'var(--text-muted)' }}>Loading sales records...</p>
          </div>
        ) : error ? (
          <div style={{ color: 'var(--accent-rose)' }}>{error}</div>
        ) : sales.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px 0', color: 'var(--text-dim)' }}>
            No sales transactions found matching filters.
          </div>
        ) : (
          <div className="table-responsive">
            <table className="custom-table">
              <thead>
                <tr>
                  <th>Receipt #</th>
                  <th>Date & Time</th>
                  <th>Customer</th>
                  <th>Cashier</th>
                  <th>Items Sold</th>
                  <th>Subtotal</th>
                  <th>Tax</th>
                  <th>Total Amount</th>
                  <th>Profit</th>
                  <th>Payment Tender</th>
                  <th style={{ textAlign: 'center' }}>Receipt</th>
                </tr>
              </thead>
              <tbody>
                {sales.map((s) => (
                  <tr key={s.id}>
                    <td><code>{s.receipt_no}</code></td>
                    <td style={{ fontSize: '0.8rem', color: 'var(--text-dim)', fontFamily: 'var(--font-mono)' }}>
                      {s.created_at ? new Date(s.created_at).toLocaleString() : 'N/A'}
                    </td>
                    <td style={{ fontWeight: 600 }}>{s.customer_name || 'Walk-in'}</td>
                    <td>
                      <span style={{ fontSize: '0.78rem', color: 'var(--accent-cyan)' }}>@{s.cashier_username}</span>
                    </td>
                    <td style={{ textAlign: 'center', fontWeight: 700 }}>{s.items_count}</td>
                    <td>${s.subtotal.toFixed(2)}</td>
                    <td>${s.tax.toFixed(2)}</td>
                    <td style={{ fontWeight: 800, color: 'var(--accent-emerald)' }}>
                      ${s.total_amount.toFixed(2)}
                    </td>
                    <td style={{ fontWeight: 700, color: 'var(--accent-cyan)' }}>
                      ${s.profit.toFixed(2)}
                    </td>
                    <td>
                      <span className="pill-tag pill-info">{s.payment_method}</span>
                    </td>
                    <td style={{ textAlign: 'center' }}>
                      <button
                        onClick={() => viewReceipt(s.id)}
                        className="btn btn-outline btn-sm"
                        title="View itemized receipt"
                      >
                        <Eye size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Itemized Receipt Modal */}
      {selectedReceipt && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ maxWidth: '460px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <span className="pill-tag pill-success">Receipt #{selectedReceipt.receipt_no}</span>
              <button
                type="button"
                onClick={() => setSelectedReceipt(null)}
                className="btn btn-outline btn-sm"
              >
                <X size={16} />
              </button>
            </div>

            <div className="receipt-paper">
              <div style={{ textAlign: 'center', borderBottom: '1px dashed #94a3b8', paddingBottom: '12px', marginBottom: '12px' }}>
                <div style={{ fontSize: '1.2rem', fontWeight: 800 }}>STOCKGUARD AI STORE</div>
                <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Itemized Sales Receipt</div>
                <div style={{ fontSize: '0.75rem', marginTop: '4px' }}>Receipt #{selectedReceipt.receipt_no}</div>
                <div style={{ fontSize: '0.72rem', color: '#64748b' }}>{selectedReceipt.date}</div>
              </div>

              <div style={{ fontSize: '0.78rem', marginBottom: '10px' }}>
                <div><strong>Customer:</strong> {selectedReceipt.customer}</div>
                <div><strong>Cashier:</strong> @{selectedReceipt.cashier}</div>
                <div><strong>Payment:</strong> {selectedReceipt.payment_method}</div>
                {selectedReceipt.notes && <div><strong>Notes:</strong> {selectedReceipt.notes}</div>}
              </div>

              <div style={{ borderTop: '1px dashed #94a3b8', borderBottom: '1px dashed #94a3b8', padding: '8px 0', margin: '8px 0' }}>
                <table style={{ width: '100%', fontSize: '0.78rem', textAlign: 'left' }}>
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th style={{ textAlign: 'center' }}>Qty</th>
                      <th style={{ textAlign: 'right' }}>Unit</th>
                      <th style={{ textAlign: 'right' }}>Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedReceipt.items.map((it, idx) => (
                      <tr key={idx}>
                        <td>{it.name}</td>
                        <td style={{ textAlign: 'center' }}>{it.quantity}</td>
                        <td style={{ textAlign: 'right' }}>${it.unit_price.toFixed(2)}</td>
                        <td style={{ textAlign: 'right' }}>${it.total_price.toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div style={{ fontSize: '0.8rem', textAlign: 'right', marginTop: '8px' }}>
                <div>Subtotal: ${selectedReceipt.subtotal.toFixed(2)}</div>
                {selectedReceipt.discount > 0 && <div>Discount: -${selectedReceipt.discount.toFixed(2)}</div>}
                <div>Tax: ${selectedReceipt.tax.toFixed(2)}</div>
                <div style={{ fontSize: '1.05rem', fontWeight: 800, marginTop: '4px', borderTop: '1px solid #0f172a', paddingTop: '4px' }}>
                  Total: ${selectedReceipt.grand_total.toFixed(2)}
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '10px', marginTop: '16px' }}>
              <button
                onClick={() => window.print()}
                className="btn btn-outline btn-block"
              >
                Print Receipt
              </button>
              <button
                onClick={() => setSelectedReceipt(null)}
                className="btn btn-primary btn-block"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
