import { useState, useEffect, useCallback } from 'react';
import { makeApiRequest } from '../utils/apiHelpers';

export interface Stock {
  rank: number;
  code: string;
  name: string;
  market_cap: number | null;
  roi_1y: number | null;
  roi_5y: number | null;
  industry: string | null;
}

export interface Benchmark {
  roi_1y: number;
  roi_5y: number;
}

interface ApiData {
  benchmark: Benchmark | null;
  stocks: Stock[];
  captured_at: string | null;
}

export function useStockData() {
  const [data, setData] = useState<ApiData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const fetchData = useCallback(async () => {
    const result = await makeApiRequest<ApiData>('/data');
    if (result.success && result.data) {
      setData(result.data);
      setError(null);
    } else {
      setError(result.message);
    }
    setLoading(false);
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    await makeApiRequest('/refresh', { method: 'POST' });

    // Poll /api/status until captured_at changes
    const prevAt = data?.captured_at ?? null;
    let attempts = 0;
    const poll = setInterval(async () => {
      attempts++;
      const status = await makeApiRequest<{ captured_at: string | null }>('/status');
      const newAt = status.data?.captured_at ?? null;
      if (newAt && newAt !== prevAt) {
        clearInterval(poll);
        await fetchData();
        setRefreshing(false);
      } else if (attempts >= 120) {
        clearInterval(poll);
        setRefreshing(false);
      }
    }, 5000);
  }, [data, fetchData]);

  return { data, loading, error, refreshing, refresh };
}
