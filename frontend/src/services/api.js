// ========================================================
// StockGuard AI - Centralized HTTP & REST API Client
// ========================================================

const BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

async function request(endpoint, options = {}) {
  const url = endpoint.startsWith('http') ? endpoint : `${BASE_URL}${endpoint}`;
  const token = localStorage.getItem('stockguard_token');

  const headers = {
    ...options.headers,
  };

  // Attach token if present and not already provided
  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  // Set default JSON Content-Type unless sending FormData
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    // If not on login or status endpoint, clear token
    if (!endpoint.includes('/auth/login') && !endpoint.includes('/auth/status')) {
      localStorage.removeItem('stockguard_token');
      localStorage.removeItem('stockguard_user');
      window.dispatchEvent(new Event('auth_logout'));
    }
  }

  // Handle blob or text download
  if (options.responseType === 'blob') {
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Download failed' }));
      throw new Error(err.detail || 'Download failed');
    }
    return response.blob();
  }

  let data;
  try {
    data = await response.json();
  } catch (e) {
    data = null;
  }

  if (!response.ok) {
    const errorMsg = data && data.detail ? data.detail : `HTTP error ${response.status}`;
    const error = new Error(errorMsg);
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

export const api = {
  // Auth API
  auth: {
    getStatus: () => request('/auth/status'),
    setupAdmin: (data) => request('/auth/setup-admin', { method: 'POST', body: JSON.stringify(data) }),
    register: (data) => request('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
    login: (data) => request('/auth/login', { method: 'POST', body: JSON.stringify(data) }),
    getMe: () => request('/auth/me'),
    changePassword: (data) => request('/auth/change-password', { method: 'POST', body: JSON.stringify(data) }),
    forgotPassword: (data) => request('/auth/forgot-password', { method: 'POST', body: JSON.stringify(data) }),
    resetPassword: (data) => request('/auth/reset-password', { method: 'POST', body: JSON.stringify(data) }),
  },

  // Users Management API
  users: {
    list: () => request('/users/'),
    create: (data) => request('/users/', { method: 'POST', body: JSON.stringify(data) }),
    resetPassword: (data) => request('/users/reset-password', { method: 'POST', body: JSON.stringify(data) }),
  },

  // Products Catalog API
  products: {
    list: (params = {}) => {
      const query = new URLSearchParams();
      if (params.search) query.append('search', params.search);
      if (params.category && params.category !== 'All') query.append('category', params.category);
      if (params.low_stock_only) query.append('low_stock_only', 'true');
      const qs = query.toString();
      return request(`/products/${qs ? `?${qs}` : ''}`);
    },
    get: (id) => request(`/products/${id}`),
    create: (data) => request('/products/', { method: 'POST', body: JSON.stringify(data) }),
    update: (id, data) => request(`/products/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id) => request(`/products/${id}`, { method: 'DELETE' }),
  },

  // Inventory & Stock Tracking API
  inventory: {
    restock: (data) => request('/inventory/restock', { method: 'POST', body: JSON.stringify(data) }),
    movements: (limit = 100) => request(`/inventory/movements?limit=${limit}`),
  },

  // Billing & Point of Sale API
  billing: {
    checkout: (data) => request('/billing/checkout', { method: 'POST', body: JSON.stringify(data) }),
    getReceipt: (saleId) => request(`/billing/receipt/${saleId}`),
  },

  // Reports & Analytics API
  reports: {
    getSales: (params = {}) => {
      const query = new URLSearchParams();
      if (params.start_date) query.append('start_date', params.start_date);
      if (params.end_date) query.append('end_date', params.end_date);
      if (params.payment_method && params.payment_method !== 'All') query.append('payment_method', params.payment_method);
      if (params.cashier) query.append('cashier', params.cashier);
      const qs = query.toString();
      return request(`/reports/sales${qs ? `?${qs}` : ''}`);
    },
    getSummary: () => request('/reports/summary'),
    exportSales: () => request('/reports/export/sales', { responseType: 'blob' }),
    exportProducts: () => request('/reports/export/products', { responseType: 'blob' }),
    exportMovements: () => request('/reports/export/movements', { responseType: 'blob' }),
  },

  // AI Vision & Shelf Scanner API
  vision: {
    getSamples: () => request('/vision/samples'),
    scanDemo: (demoKey, confidence = 0.25) =>
      request('/vision/scan-demo', {
        method: 'POST',
        body: JSON.stringify({ demo_key: demoKey, confidence }),
      }),
    scanUpload: (file, confidence = 0.25) => {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('confidence', confidence.toString());
      return request('/vision/scan-upload', {
        method: 'POST',
        body: formData,
      });
    },
    syncDetections: (countsByClass, location = 'Shelf Bay 1') =>
      request('/vision/sync', {
        method: 'POST',
        body: JSON.stringify({ counts_by_class: countsByClass, location }),
      }),
    getAudits: () => request('/vision/audits'),
  },

  // Health Probe
  health: {
    check: () => request('/health'),
  },
};
