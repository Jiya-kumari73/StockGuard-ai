import React, { useState, useEffect } from 'react';
import {
  ShoppingCart,
  Plus,
  Minus,
  Trash2,
  Search,
  CheckCircle,
  Printer,
  X,
  CreditCard,
  DollarSign,
  AlertCircle,
  RefreshCw
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export default function PosPage() {
  const { user } = useAuth();

  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');

  // Cart State
  const [cart, setCart] = useState([]);
  const [paymentMethod, setPaymentMethod] = useState('Cash');
  const [customerName, setCustomerName] = useState('Walk-in Customer');
  const [discountAmount, setDiscountAmount] = useState(0.0);
  const [taxRatePct, setTaxRatePct] = useState(5.0);
  const [orderNotes, setOrderNotes] = useState('');

  // Checkout State
  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [checkoutError, setCheckoutError] = useState('');
  const [completedReceipt, setCompletedReceipt] = useState(null);

  const categories = ['All', 'Beverages', 'Fresh Produce', 'Packaged Snacks', 'Pantry', 'Media'];

  const loadProducts = async () => {
    setLoading(true);
    try {
      const data = await api.products.list();
      setProducts(data);
    } catch (err) {
      setError(err.message || 'Failed to load products');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProducts();
  }, []);

  // Filter products by search and category
  const filteredProducts = products.filter((p) => {
    const matchesSearch =
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.sku.toLowerCase().includes(search.toLowerCase());
    const matchesCat = category === 'All' || p.category === category;
    return matchesSearch && matchesCat;
  });

  const addToCart = (product) => {
    if (product.quantity <= 0) {
      alert(`Product '${product.name}' is out of stock!`);
      return;
    }

    setCart((prev) => {
      const existing = prev.find((item) => item.product.id === product.id);
      if (existing) {
        if (existing.quantity >= product.quantity) {
          alert(`Cannot add more than available stock (${product.quantity})!`);
          return prev;
        }
        return prev.map((item) =>
          item.product.id === product.id
            ? { ...item, quantity: item.quantity + 1 }
            : item
        );
      }
      return [...prev, { product, quantity: 1 }];
    });
  };

  const updateCartQty = (productId, delta) => {
    setCart((prev) => {
      return prev
        .map((item) => {
          if (item.product.id === productId) {
            const newQty = item.quantity + delta;
            if (newQty <= 0) return null;
            if (newQty > item.product.quantity) {
              alert(`Cannot exceed available stock (${item.product.quantity})!`);
              return item;
            }
            return { ...item, quantity: newQty };
          }
          return item;
        })
        .filter(Boolean);
    });
  };

  const removeFromCart = (productId) => {
    setCart((prev) => prev.filter((item) => item.product.id !== productId));
  };

  const clearCart = () => {
    setCart([]);
    setDiscountAmount(0);
    setOrderNotes('');
  };

  // Calculations
  const subtotal = cart.reduce((acc, item) => acc + item.quantity * item.product.selling_price, 0);
  const effectiveDiscount = Math.min(subtotal, Math.max(0, discountAmount));
  const taxable = Math.max(0, subtotal - effectiveDiscount);
  const tax = taxable * (taxRatePct / 100);
  const grandTotal = taxable + tax;

  const handleCheckout = async () => {
    if (cart.length === 0) {
      alert('Cart is empty!');
      return;
    }

    setCheckoutError('');
    setCheckoutLoading(true);

    try {
      const payload = {
        cart_items: cart.map((i) => ({
          product_id: i.product.id,
          quantity: i.quantity,
        })),
        payment_method: paymentMethod,
        customer_name: customerName,
        discount_amount: parseFloat(discountAmount) || 0.0,
        tax_rate_pct: parseFloat(taxRatePct) || 0.0,
        notes: orderNotes,
      };

      const receipt = await api.billing.checkout(payload);
      setCompletedReceipt(receipt);
      clearCart();
      loadProducts(); // refresh remaining stock
    } catch (err) {
      setCheckoutError(err.message || 'Checkout failed');
    } finally {
      setCheckoutLoading(false);
    }
  };

  return (
    <div>
      <div className="pos-container">
        {/* Left: Product Selector */}
        <div>
          {/* Search & Filter Header */}
          <div className="card" style={{ padding: '16px 20px', marginBottom: '16px' }}>
            <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
              <div style={{ position: 'relative', flex: 1, minWidth: '220px' }}>
                <input
                  type="text"
                  placeholder="Scan SKU or search product..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="form-control"
                  style={{ paddingLeft: '36px' }}
                />
                <Search size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-dim)' }} />
              </div>

              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="form-control"
                style={{ width: 'auto' }}
              >
                {categories.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Product Cards Grid */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))',
            gap: '14px',
            maxHeight: 'calc(100vh - 220px)',
            overflowY: 'auto',
            paddingRight: '6px'
          }}>
            {filteredProducts.map((p) => {
              const inCart = cart.find((i) => i.product.id === p.id);
              const isOut = p.quantity <= 0;
              return (
                <div
                  key={p.id}
                  onClick={() => !isOut && addToCart(p)}
                  style={{
                    background: isOut ? 'rgba(30, 41, 59, 0.3)' : 'var(--bg-card)',
                    border: inCart ? '1px solid var(--accent-cyan)' : '1px solid var(--border-color)',
                    borderRadius: 'var(--radius-md)',
                    padding: '14px',
                    cursor: isOut ? 'not-allowed' : 'pointer',
                    opacity: isOut ? 0.6 : 1,
                    transition: 'all 0.2s ease',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    position: 'relative'
                  }}
                >
                  {inCart && (
                    <span style={{
                      position: 'absolute',
                      top: '8px',
                      right: '8px',
                      background: 'var(--accent-cyan)',
                      color: '#090d16',
                      fontWeight: 800,
                      fontSize: '0.72rem',
                      width: '22px',
                      height: '22px',
                      borderRadius: '50%',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center'
                    }}>
                      {inCart.quantity}
                    </span>
                  )}

                  <div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-dim)', fontWeight: 700 }}>
                      {p.sku}
                    </div>
                    <div style={{ fontWeight: 700, fontSize: '0.92rem', marginTop: '4px', lineHeight: 1.3 }}>
                      {p.name}
                    </div>
                  </div>

                  <div style={{ marginTop: '14px', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
                    <div>
                      <div style={{ fontSize: '1.15rem', fontWeight: 800, color: 'var(--accent-emerald)' }}>
                        ${p.selling_price.toFixed(2)}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: isOut ? 'var(--accent-rose)' : 'var(--text-muted)' }}>
                        {isOut ? 'Out of Stock' : `${p.quantity} in stock`}
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={isOut}
                      className="btn btn-primary btn-sm"
                      style={{ padding: '4px 8px' }}
                    >
                      <Plus size={14} />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right: Cart & Checkout Panel */}
        <div className="pos-cart-panel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <ShoppingCart size={20} style={{ color: 'var(--accent-cyan)' }} />
              <h2 style={{ fontSize: '1.15rem', fontWeight: 800 }}>Current Order ({cart.length})</h2>
            </div>
            {cart.length > 0 && (
              <button onClick={clearCart} className="btn btn-outline btn-sm">
                Clear
              </button>
            )}
          </div>

          {checkoutError && (
            <div style={{
              background: 'rgba(244, 63, 94, 0.15)',
              color: 'var(--accent-rose)',
              padding: '10px 12px',
              borderRadius: 'var(--radius-md)',
              fontSize: '0.84rem',
              marginBottom: '12px'
            }}>
              {checkoutError}
            </div>
          )}

          {/* Cart Item List */}
          <div className="pos-cart-items">
            {cart.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '50px 0', color: 'var(--text-dim)' }}>
                Your cart is empty. Click on products to add items.
              </div>
            ) : (
              cart.map((item) => (
                <div key={item.product.id} className="cart-item-row">
                  <div style={{ flex: 1, paddingRight: '12px' }}>
                    <div style={{ fontWeight: 700, fontSize: '0.88rem' }}>{item.product.name}</div>
                    <div style={{ fontSize: '0.74rem', color: 'var(--text-dim)' }}>
                      ${item.product.selling_price.toFixed(2)} each
                    </div>
                  </div>

                  {/* Quantity controls */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <button
                      onClick={() => updateCartQty(item.product.id, -1)}
                      className="cart-item-qty-btn"
                    >
                      <Minus size={12} />
                    </button>
                    <span style={{ fontWeight: 800, width: '24px', textAlign: 'center' }}>
                      {item.quantity}
                    </span>
                    <button
                      onClick={() => updateCartQty(item.product.id, 1)}
                      className="cart-item-qty-btn"
                    >
                      <Plus size={12} />
                    </button>
                  </div>

                  <div style={{ width: '80px', textAlign: 'right', fontWeight: 800 }}>
                    ${(item.quantity * item.product.selling_price).toFixed(2)}
                  </div>

                  <button
                    onClick={() => removeFromCart(item.product.id)}
                    style={{ background: 'none', border: 'none', color: 'var(--text-dim)', cursor: 'pointer', marginLeft: '8px' }}
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              ))
            )}
          </div>

          {/* Checkout Controls */}
          <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '10px', marginBottom: '12px' }}>
              <div>
                <label className="form-label">Customer Name</label>
                <input
                  type="text"
                  className="form-control"
                  style={{ padding: '8px 12px' }}
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                />
              </div>

              <div>
                <label className="form-label">Payment Method</label>
                <select
                  className="form-control"
                  style={{ padding: '8px 12px' }}
                  value={paymentMethod}
                  onChange={(e) => setPaymentMethod(e.target.value)}
                >
                  <option value="Cash">Cash</option>
                  <option value="Card">Credit / Debit Card</option>
                  <option value="UPI">UPI / Digital QR</option>
                  <option value="Credit">Store Credit</option>
                </select>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '16px' }}>
              <div>
                <label className="form-label">Discount ($)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  className="form-control"
                  style={{ padding: '8px 12px' }}
                  value={discountAmount}
                  onChange={(e) => setDiscountAmount(parseFloat(e.target.value) || 0)}
                />
              </div>
              <div>
                <label className="form-label">Tax Rate (%)</label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  className="form-control"
                  style={{ padding: '8px 12px' }}
                  value={taxRatePct}
                  onChange={(e) => setTaxRatePct(parseFloat(e.target.value) || 0)}
                />
              </div>
            </div>

            {/* Financial Summary */}
            <div style={{ background: 'rgba(30, 41, 59, 0.4)', padding: '14px', borderRadius: 'var(--radius-md)', marginBottom: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.86rem', marginBottom: '4px' }}>
                <span style={{ color: 'var(--text-muted)' }}>Subtotal:</span>
                <span>${subtotal.toFixed(2)}</span>
              </div>
              {effectiveDiscount > 0 && (
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.86rem', color: 'var(--accent-amber)', marginBottom: '4px' }}>
                  <span>Discount:</span>
                  <span>-${effectiveDiscount.toFixed(2)}</span>
                </div>
              )}
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.86rem', marginBottom: '8px' }}>
                <span style={{ color: 'var(--text-muted)' }}>Tax ({taxRatePct}%):</span>
                <span>${tax.toFixed(2)}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '1.25rem', fontWeight: 800, borderTop: '1px solid var(--border-color)', paddingTop: '8px', color: 'var(--accent-emerald)' }}>
                <span>Grand Total:</span>
                <span>${grandTotal.toFixed(2)}</span>
              </div>
            </div>

            <button
              onClick={handleCheckout}
              disabled={cart.length === 0 || checkoutLoading}
              className="btn btn-success btn-block"
              style={{ padding: '12px', fontSize: '1rem' }}
            >
              {checkoutLoading ? 'Processing Checkout...' : `Charge $${grandTotal.toFixed(2)} (${paymentMethod})`}
            </button>
          </div>
        </div>
      </div>

      {/* Completed Sale Receipt Modal */}
      {completedReceipt && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ maxWidth: '440px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <span className="pill-tag pill-success">Sale Completed</span>
              <button
                type="button"
                onClick={() => setCompletedReceipt(null)}
                className="btn btn-outline btn-sm"
              >
                <X size={16} />
              </button>
            </div>

            {/* Receipt Paper */}
            <div className="receipt-paper" id="printable-receipt">
              <div style={{ textAlign: 'center', borderBottom: '1px dashed #94a3b8', paddingBottom: '12px', marginBottom: '12px' }}>
                <div style={{ fontSize: '1.2rem', fontWeight: 800 }}>STOCKGUARD AI STORE</div>
                <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Tax Invoice & Sales Receipt</div>
                <div style={{ fontSize: '0.75rem', marginTop: '4px' }}>Receipt #{completedReceipt.receipt_no}</div>
                <div style={{ fontSize: '0.72rem', color: '#64748b' }}>{completedReceipt.date}</div>
              </div>

              <div style={{ fontSize: '0.78rem', marginBottom: '10px' }}>
                <div><strong>Customer:</strong> {completedReceipt.customer}</div>
                <div><strong>Cashier:</strong> @{completedReceipt.cashier}</div>
                <div><strong>Payment:</strong> {completedReceipt.payment_method}</div>
              </div>

              <div style={{ borderTop: '1px dashed #94a3b8', borderBottom: '1px dashed #94a3b8', padding: '8px 0', margin: '8px 0' }}>
                <table style={{ width: '100%', fontSize: '0.78rem', textAlign: 'left' }}>
                  <thead>
                    <tr>
                      <th>Item</th>
                      <th style={{ textAlign: 'center' }}>Qty</th>
                      <th style={{ textAlign: 'right' }}>Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {completedReceipt.items.map((it, idx) => (
                      <tr key={idx}>
                        <td>{it.name}</td>
                        <td style={{ textAlign: 'center' }}>{it.quantity}</td>
                        <td style={{ textAlign: 'right' }}>${it.total_price.toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div style={{ fontSize: '0.8rem', textAlign: 'right', marginTop: '8px' }}>
                <div>Subtotal: ${completedReceipt.subtotal.toFixed(2)}</div>
                {completedReceipt.discount > 0 && <div>Discount: -${completedReceipt.discount.toFixed(2)}</div>}
                <div>Tax: ${completedReceipt.tax.toFixed(2)}</div>
                <div style={{ fontSize: '1.05rem', fontWeight: 800, marginTop: '4px', borderTop: '1px solid #0f172a', paddingTop: '4px' }}>
                  Total: ${completedReceipt.grand_total.toFixed(2)}
                </div>
              </div>

              <div style={{ textAlign: 'center', fontSize: '0.7rem', color: '#64748b', marginTop: '16px', borderTop: '1px dashed #94a3b8', paddingTop: '8px' }}>
                Thank you for shopping with us!<br />
                Inventory deducted atomically.
              </div>
            </div>

            <div style={{ display: 'flex', gap: '10px', marginTop: '16px' }}>
              <button
                onClick={() => window.print()}
                className="btn btn-outline btn-block"
              >
                <Printer size={16} />
                <span>Print Slip</span>
              </button>
              <button
                onClick={() => setCompletedReceipt(null)}
                className="btn btn-primary btn-block"
              >
                Done / Next Sale
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
