import React from 'react';
import Header from './components/common/Header';
import BenchmarkBar from './components/BenchmarkBar';
import StockTable from './components/StockTable';
import { useStockData } from './hooks/useStockData';

function formatDate(iso: string | null) {
  if (!iso) return undefined;
  return new Date(iso).toLocaleString();
}

const App: React.FC = () => {
  const { data, loading, error, refreshing, refresh } = useStockData();

  return (
    <div className="min-h-screen bg-gray-50">
      <Header
        lastUpdated={formatDate(data?.captured_at ?? null)}
        onRefresh={refresh}
        isRefreshing={refreshing}
      />
      <main className="max-w-7xl mx-auto px-4 py-6 flex flex-col gap-6">
        {loading && (
          <div className="text-center py-16 text-gray-400">Loading data...</div>
        )}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">
            {error}
          </div>
        )}
        {!loading && !error && !data?.benchmark && (
          <div className="text-center py-16 text-gray-500">
            <p className="text-lg font-medium">No data yet.</p>
            <p className="text-sm mt-1">Click <strong>Refresh Data</strong> to fetch the latest Taiwan stock ROI data. This takes about 5–10 minutes.</p>
          </div>
        )}
        {data?.benchmark && (
          <>
            <BenchmarkBar benchmark={data.benchmark} />
            <StockTable stocks={data.stocks} benchmark={data.benchmark} />
          </>
        )}
      </main>
    </div>
  );
};

export default App;
