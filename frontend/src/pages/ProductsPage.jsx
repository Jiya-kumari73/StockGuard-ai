import React, { useState, useEffect } from 'react';
import {
  Package,
  Plus,
  Search,
  Filter,
  Download,
  Edit2,
  Trash2,
  AlertTriangle,
  RefreshCw,
  X,
  Check
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export default function ProductsPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [lowStockOnly, setLowStockOnly] = useState(false);

  // Modal State
  const [modalOpen, setModalOpen] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editId, setEditId] = useState(null);
  const [formData, setFormData] = useState({
    sku: '',
    name: '',
    category: 'Beverages',
    cost_price: 1.0,
    selling_price: 2.0,
    quantity: 20,
    min_stock_level: 5,
    max_capacity: 50,
    yolo_mapping: '',
    expected_shelf_count: 10,
  });
  const [modalError, setModalError] = useState('');
  const [modalLoading, setModalLoading] = useState(false);

  const categories = ['All', 'Beverages', 'Fresh Produce', 'Packaged Snacks', 'Pantry', 'Media', 'General'];

  const loadProducts = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.products.list({ search, category, low_stock_only: lowStockOnly });
      setProducts(data);
    } catch (err) {
      setError(err.message || 'Failed to load products');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProducts();
  }, [category, lowStockOnly]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadProducts();
  };

  const handleExportCSV = async () => {
    try {
      const blob = await api.reports.exportProducts();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `products_catalog_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (err) {
      alert(`Export failed: ${err.message}`);
    }
  };

  const openAddModal = () => {
    setIsEditing(false);
    setEditId(null);
    setFormData({
      sku: '',
      name: '',
      category: 'Beverages',
      cost_price: 1.0,
      selling_price: 2.0,
      quantity: 20,
      min_stock_level: 5,
      max_capacity: 50,
      yolo_mapping: 'bottle',
      expected_shelf_count: 10,
    });
    setModalError('');
    setModalOpen(true);
  };

  const openEditModal = (p) => {
    setIsEditing(true);
    setEditId(p.id);
    setFormData({
      sku: p.sku,
      name: p.name,
      category: p.category,
      cost_price: p.cost_price,
      selling_price: p.selling_price,
      quantity: p.quantity,
      min_stock_level: p.min_stock_level,
      max_capacity: p.max_capacity,
      yolo_mapping: p.yolo_mapping || '',
      expected_shelf_count: p.expected_shelf_count,
    });
    setModalError('');
    setModalOpen(true);
  };

  const handleModalSubmit = async (e) => {
    e.preventDefault();
    setModalError('');
    setModalLoading(true);

    try {
      if (isEditing) {
        await api.products.update(editId, formData);
      } else {
        await api.products.create(formData);
      }
      setModalOpen(false);
      loadProducts();
    } catch (err) {
      setModalError(err.message || 'Operation failed');
    } finally {
      setModalLoading(false);
    }
  };

  const handleDelete = async (p) => {
    if (!window.confirm(`Are you sure you want to delete product '${p.name}' (SKU: ${p.sku})?`)) return;
    try {
      await api.products.delete(p.id);
      loadProducts();
    } catch (err) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  return (
    <div>
      {/* Action Header */}
      <div className="card" style={{ padding: '18px 24px', marginBottom: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
          <form onSubmit={handleSearchSubmit} style={{ display: 'flex', gap: '10px', flex: '1', minWidth: '280px', maxWidth: '480px' }}>
            <div style={{ position: 'relative', width: '100%' }}>
              <input
                type="text"
                placeholder="Search by SKU or Product Name..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="form-control"
                style={{ paddingLeft: '38px' }}
              />
              <Search size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-dim)' }} />
            </div>
            <button type="submit" className="btn btn-outline">
              Search
            </button>
          </form>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Filter size={16} style={{ color: 'var(--text-muted)' }} />
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="form-control"
                style={{ width: 'auto', padding: '8px 12px' }}
              >
                {categories.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>

            <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.85rem', cursor: 'pointer', color: lowStockOnly ? 'var(--accent-rose)' : 'var(--text-muted)' }}>
              <input
                type="checkbox"
                checked={lowStockOnly}
                onChange={(e) => setLowStockOnly(e.target.checked)}
              />
              <span>Low Stock Alert</span>
            </label>

            <button onClick={handleExportCSV} className="btn btn-outline btn-sm">
              <Download size={14} />
              <span>Export CSV</span>
            </button>

            <button onClick={openAddModal} className="btn btn-primary btn-sm">
              <Plus size={16} />
              <span>Add Product</span>
            </button>
          </div>
        </div>
      </div>

      {/* Products Table */}
      <div className="card">
        {loading ? (
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <RefreshCw size={30} className="animate-spin" style={{ color: 'var(--accent-cyan)', margin: '0 auto 12px' }} />
            <p style={{ color: 'var(--text-muted)' }}>Loading catalog...</p>
          </div>
        ) : error ? (
          <div style={{ color: 'var(--accent-rose)' }}>{error}</div>
        ) : products.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px 0', color: 'var(--text-dim)' }}>
            No products found matching your filter criteria.
          </div>
        ) : (
          <div className="table-responsive">
            <table className="custom-table">
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Product Details</th>
                  <th>Category</th>
                  <th>Cost Price</th>
                  <th>Retail Price</th>
                  <th>Margin %</th>
                  <th>Stock Available</th>
                  <th>Inventory Value</th>
                  <th>YOLO Vision Class</th>
                  <th style={{ textAlign: 'center' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <code>{p.sku}</code>
                    </td>
                    <td>
                      <div style={{ fontWeight: 700 }}>{p.name}</div>
                      <div style={{ fontSize: '0.74rem', color: 'var(--text-dim)' }}>
                        Capacity: {p.max_capacity} | Min: {p.min_stock_level}
                      </div>
                    </td>
                    <td>
                      <span className="pill-tag pill-info">{p.category}</span>
                    </td>
                    <td>${p.cost_price.toFixed(2)}</td>
                    <td style={{ fontWeight: 800 }}>${p.selling_price.toFixed(2)}</td>
                    <td>
                      <span style={{ color: p.profit_margin_pct >= 40 ? 'var(--accent-emerald)' : 'var(--accent-amber)', fontWeight: 700 }}>
                        {p.profit_margin_pct}%
                      </span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontWeight: 800, color: p.is_low_stock ? 'var(--accent-rose)' : 'var(--text-main)' }}>
                          {p.quantity}
                        </span>
                        {p.is_low_stock && (
                          <span className="pill-tag pill-danger" style={{ fontSize: '0.62rem' }}>LOW</span>
                        )}
                      </div>
                    </td>
                    <td style={{ fontWeight: 800, color: 'var(--accent-cyan)' }}>
                      ${p.inventory_value.toFixed(2)}
                    </td>
                    <td>
                      {p.yolo_mapping ? (
                        <span className="pill-tag pill-success">{p.yolo_mapping}</span>
                      ) : (
                        <span style={{ color: 'var(--text-dim)', fontSize: '0.78rem' }}>None</span>
                      )}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '6px', justifyContent: 'center' }}>
                        <button
                          onClick={() => openEditModal(p)}
                          className="btn btn-outline btn-sm"
                          title="Edit Product"
                        >
                          <Edit2 size={14} />
                        </button>
                        {isAdmin && (
                          <button
                            onClick={() => handleDelete(p)}
                            className="btn btn-danger btn-sm"
                            title="Delete Product"
                          >
                            <Trash2 size={14} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add / Edit Product Modal */}
      {modalOpen && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
              <h3 style={{ fontSize: '1.25rem', fontWeight: 800 }}>
                {isEditing ? `Edit Product: ${formData.name}` : 'Add New Product to Catalog'}
              </h3>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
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

            <form onSubmit={handleModalSubmit}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '14px' }}>
                <div className="form-group">
                  <label className="form-label">SKU Code</label>
                  <input
                    type="text"
                    required
                    className="form-control"
                    placeholder="e.g. BEV-01"
                    value={formData.sku}
                    onChange={(e) => setFormData({ ...formData, sku: e.target.value.toUpperCase() })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Product Name</label>
                  <input
                    type="text"
                    required
                    className="form-control"
                    placeholder="e.g. Soda Can 330ml"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                <div className="form-group">
                  <label className="form-label">Category</label>
                  <select
                    className="form-control"
                    value={formData.category}
                    onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                  >
                    {categories.filter((c) => c !== 'All').map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">YOLO Class Mapping</label>
                  <select
                    className="form-control"
                    value={formData.yolo_mapping}
                    onChange={(e) => setFormData({ ...formData, yolo_mapping: e.target.value })}
                  >
                    <option value="">-- None --</option>
                    <option value="bottle">bottle (Beverages)</option>
                    <option value="cup">cup (Cans & Tumblers)</option>
                    <option value="banana">banana (Fresh Produce)</option>
                    <option value="apple">apple (Fresh Produce)</option>
                    <option value="orange">orange (Fresh Produce)</option>
                    <option value="sandwich">sandwich (Packaged Snacks)</option>
                    <option value="bowl">bowl (Cereals & Pantry)</option>
                    <option value="book">book (Media & Guides)</option>
                  </select>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                <div className="form-group">
                  <label className="form-label">Unit Cost Price ($)</label>
                  <input
                    type="number"
                    step="0.01"
                    required
                    className="form-control"
                    value={formData.cost_price}
                    onChange={(e) => setFormData({ ...formData, cost_price: parseFloat(e.target.value) || 0 })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Retail Selling Price ($)</label>
                  <input
                    type="number"
                    step="0.01"
                    required
                    className="form-control"
                    value={formData.selling_price}
                    onChange={(e) => setFormData({ ...formData, selling_price: parseFloat(e.target.value) || 0 })}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '14px' }}>
                <div className="form-group">
                  <label className="form-label">Stock Quantity</label>
                  <input
                    type="number"
                    required
                    className="form-control"
                    value={formData.quantity}
                    onChange={(e) => setFormData({ ...formData, quantity: parseInt(e.target.value, 10) || 0 })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Min Stock Level</label>
                  <input
                    type="number"
                    required
                    className="form-control"
                    value={formData.min_stock_level}
                    onChange={(e) => setFormData({ ...formData, min_stock_level: parseInt(e.target.value, 10) || 0 })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Planogram Expected</label>
                  <input
                    type="number"
                    required
                    className="form-control"
                    value={formData.expected_shelf_count}
                    onChange={(e) => setFormData({ ...formData, expected_shelf_count: parseInt(e.target.value, 10) || 0 })}
                  />
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="btn btn-outline"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={modalLoading}
                  className="btn btn-primary"
                >
                  {modalLoading ? 'Saving...' : isEditing ? 'Save Changes' : 'Create Product'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
