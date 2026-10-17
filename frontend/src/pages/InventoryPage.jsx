import React, { useState, useEffect } from 'react';
import {
  ClipboardList,
  PlusCircle,
  Download,
  Search,
  RefreshCw,
  ArrowUp,
  ArrowDown,
  Layers,
  X
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export default function InventoryPage() {
  const { user } = useAuth();
  const [movements, setMovements] = useState([]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Restock Modal State
  const [restockModalOpen, setRestockModalOpen] = useState(false);
  const [selectedProductId, setSelectedProductId] = useState('');
  const [restockQty, setRestockQty] = useState(25);
  const [restockReason, setRestockReason] = useState('Restock Shipment from Supplier');
  const [modalLoading, setModalLoading] = useState(false);
  const [modalError, setModalError] = useState('');

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const [movesData, prodsData] = await Promise.all([
        api.inventory.movements(150),
        api.products.list()
      ]);
      setMovements(movesData);
      setProducts(prodsData);
      if (prodsData.length > 0 && !selectedProductId) {
        setSelectedProductId(prodsData[0].id);
      }
    } catch (err) {
      setError(err.message || 'Failed to load inventory data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRestockSubmit = async (e) => {
    e.preventDefault();
    setModalError('');
    setModalLoading(true);
    try {
      await api.inventory.restock({
        product_id: parseInt(selectedProductId, 10),
        quantity_to_add: parseInt(restockQty, 10),
        reason: restockReason
      });
      setRestockModalOpen(false);
      loadData();
    } catch (err) {
      setModalError(err.message || 'Restock failed');
    } finally {
      setModalLoading(false);
    }
  };

  const handleExportCSV = async () => {
    try {
      const blob = await api.reports.exportMovements();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `stock_movements_ledger_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (err) {
      alert(`Export failed: ${err.message}`);
    }
  };

  return (
    <div>
      {/* Top Banner & Restock Action */}
      <div className="card" style={{ padding: '18px 24px', marginBottom: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '14px' }}>
          <div>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Audit Ledger & Movement Tracking</h2>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '2px' }}>
              Full chronological record of every restock, point of sale transaction, and manual inventory adjustment.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '10px' }}>
            <button onClick={handleExportCSV} className="btn btn-outline btn-sm">
              <Download size={14} />
              <span>Export Ledger CSV</span>
            </button>
            <button onClick={() => setRestockModalOpen(true)} className="btn btn-success btn-sm">
              <PlusCircle size={16} />
              <span>Restock Inventory</span>
            </button>
          </div>
        </div>
      </div>

      {/* Movements Table */}
      <div className="card">
        {loading ? (
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <RefreshCw size={30} className="animate-spin" style={{ color: 'var(--accent-cyan)', margin: '0 auto 12px' }} />
            <p style={{ color: 'var(--text-muted)' }}>Loading ledger movements...</p>
          </div>
        ) : error ? (
          <div style={{ color: 'var(--accent-rose)' }}>{error}</div>
        ) : movements.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px 0', color: 'var(--text-dim)' }}>
            No stock movements recorded yet.
          </div>
        ) : (
          <div className="table-responsive">
            <table className="custom-table">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>SKU</th>
                  <th>Product</th>
                  <th>Change Event</th>
                  <th>Units Delta</th>
                  <th>Previous Stock</th>
                  <th>New Stock</th>
                  <th>Reason / Reference</th>
                  <th>Recorded By</th>
                </tr>
              </thead>
              <tbody>
                {movements.map((m) => {
                  const isPositive = m.quantity_change > 0;
                  const dateStr = m.created_at ? new Date(m.created_at).toLocaleString() : 'N/A';
                  return (
                    <tr key={m.id}>
                      <td style={{ fontSize: '0.78rem', color: 'var(--text-dim)', fontFamily: 'var(--font-mono)' }}>
                        {dateStr}
                      </td>
                      <td><code>{m.sku}</code></td>
                      <td style={{ fontWeight: 700 }}>{m.product_name}</td>
                      <td>
                        <span className={`pill-tag ${
                          m.change_type === 'RESTOCK'
                            ? 'pill-success'
                            : m.change_type === 'SALE'
                            ? 'pill-info'
                            : m.change_type === 'INITIAL_STOCK'
                            ? 'pill-warning'
                            : 'pill-danger'
                        }`}>
                          {m.change_type}
                        </span>
                      </td>
                      <td style={{ fontWeight: 800, color: isPositive ? 'var(--accent-emerald)' : 'var(--accent-rose)' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                          {isPositive ? <ArrowUp size={14} /> : <ArrowDown size={14} />}
                          <span>{isPositive ? `+${m.quantity_change}` : m.quantity_change}</span>
                        </div>
                      </td>
                      <td style={{ color: 'var(--text-muted)' }}>{m.previous_stock}</td>
                      <td style={{ fontWeight: 800, color: 'var(--accent-cyan)' }}>{m.new_stock}</td>
                      <td style={{ fontSize: '0.84rem' }}>{m.reason}</td>
                      <td>
                        <span style={{ fontSize: '0.78rem', color: 'var(--text-dim)' }}>@{m.user_username}</span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Restock Modal */}
      {restockModalOpen && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
              <h3 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Restock Product Inventory</h3>
              <button
                type="button"
                onClick={() => setRestockModalOpen(false)}
                className="btn btn-outline btn-sm"
              >
                <X size={18} />
              </button>
            </div>

            {modalError && (
              <div style={{
                background: 'rgba(244, 63, 94, 0.15)',
                color: 'var(--accent-rose)',
                padding: '10px 14px',
                borderRadius: 'var(--radius-md)',
                marginBottom: '16px',
                fontSize: '0.84rem'
              }}>
                {modalError}
              </div>
            )}

            <form onSubmit={handleRestockSubmit}>
              <div className="form-group">
                <label className="form-label">Select Product to Restock</label>
                <select
                  className="form-control"
                  value={selectedProductId}
                  onChange={(e) => setSelectedProductId(e.target.value)}
                  required
                >
                  {products.map((p) => (
                    <option key={p.id} value={p.id}>
                      [{p.sku}] {p.name} (Current Stock: {p.quantity})
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Quantity to Add (Units)</label>
                <input
                  type="number"
                  min="1"
                  required
                  className="form-control"
                  value={restockQty}
                  onChange={(e) => setRestockQty(parseInt(e.target.value, 10) || 1)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Restock Reason / Reference</label>
                <input
                  type="text"
                  required
                  className="form-control"
                  placeholder="e.g. Shipment PO #9942, Supplier Restock"
                  value={restockReason}
                  onChange={(e) => setRestockReason(e.target.value)}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '24px' }}>
                <button
                  type="button"
                  onClick={() => setRestockModalOpen(false)}
                  className="btn btn-outline"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={modalLoading}
                  className="btn btn-success"
                >
                  {modalLoading ? 'Updating Stock...' : 'Confirm Stock Addition'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
