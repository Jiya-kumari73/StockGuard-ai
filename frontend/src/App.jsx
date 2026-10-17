import React, { useState } from 'react';
import { useAuth } from './hooks/useAuth';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import AuthPage from './pages/AuthPage';
import DashboardPage from './pages/DashboardPage';
import ProductsPage from './pages/ProductsPage';
import InventoryPage from './pages/InventoryPage';
import PosPage from './pages/PosPage';
import ShelfScannerPage from './pages/ShelfScannerPage';
import ReportsPage from './pages/ReportsPage';
import AccountPage from './pages/AccountPage';
import { RefreshCw } from 'lucide-react';

export default function App() {
  const { isAuthenticated, loading, setupRequired } = useAuth();
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [sidebarOpen, setSidebarOpen] = useState(false);

  if (loading) {
    return (
      <div style={{
        minHeight: '100vh',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'var(--bg-primary)',
        color: 'var(--text-main)',
      }}>
        <div style={{ fontSize: '3rem', marginBottom: '16px' }}>🛡️</div>
        <RefreshCw size={32} className="animate-spin" style={{ color: 'var(--accent-cyan)', marginBottom: '16px' }} />
        <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Initializing StockGuard AI...</h2>
      </div>
    );
  }

  if (setupRequired || !isAuthenticated) {
    return <AuthPage />;
  }

  const renderPage = () => {
    switch (currentPage) {
      case 'dashboard':
        return <DashboardPage navigateTo={setCurrentPage} />;
      case 'products':
        return <ProductsPage />;
      case 'inventory':
        return <InventoryPage />;
      case 'pos':
        return <PosPage />;
      case 'scanner':
        return <ShelfScannerPage />;
      case 'reports':
        return <ReportsPage />;
      case 'account':
        return <AccountPage />;
      default:
        return <DashboardPage navigateTo={setCurrentPage} />;
    }
  };

  return (
    <div className="app-container">
      {/* Sidebar Overlay for Mobile */}
      {sidebarOpen && (
        <div
          onClick={() => setSidebarOpen(false)}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.6)',
            backdropFilter: 'blur(4px)',
            zIndex: 90,
          }}
        />
      )}

      {/* Main Sidebar */}
      <Sidebar
        currentPage={currentPage}
        setCurrentPage={setCurrentPage}
        isOpen={sidebarOpen}
        setIsOpen={setSidebarOpen}
      />

      {/* Main Wrapper */}
      <div className="main-wrapper">
        <Header
          currentPage={currentPage}
          toggleSidebar={() => setSidebarOpen(!sidebarOpen)}
        />
        <main className="content-body">
          {renderPage()}
        </main>
      </div>
    </div>
  );
}
