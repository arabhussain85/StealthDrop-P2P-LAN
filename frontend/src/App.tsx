import { useState } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import TopBar from '@/components/layout/TopBar';
import Sidebar from '@/components/layout/Sidebar';
import Dashboard from '@/pages/Dashboard';
import History from '@/pages/History';
import SettingsPage from '@/pages/Settings';
import IncomingTransferModal from '@/components/modals/IncomingTransferModal';
import ToastProvider from '@/components/notifications/ToastProvider';
import { useWebSocket } from '@/hooks/useWebSocket';
import './index.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 2, refetchOnWindowFocus: false },
  },
});

function AppContent() {
  const [currentPage, setCurrentPage] = useState('dashboard');
  useWebSocket();

  const renderPage = () => {
    switch (currentPage) {
      case 'dashboard':
        return <Dashboard />;
      case 'history':
        return <History />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <Dashboard />;
    }
  };

  return (
    <div className="h-screen flex flex-col overflow-hidden">
      <TopBar
        onSettingsClick={() => setCurrentPage('settings')}
        currentPage={currentPage}
        onPageChange={setCurrentPage}
      />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />
        <main className="flex-1 overflow-hidden flex flex-col" style={{ background: 'var(--bg-primary)' }}>
          {renderPage()}
        </main>
      </div>
      <IncomingTransferModal />
      <ToastProvider />
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AppContent />
    </QueryClientProvider>
  );
}
