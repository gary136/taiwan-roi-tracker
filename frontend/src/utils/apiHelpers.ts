export const getApiBaseUrl = (): string => {
  if (process.env.REACT_APP_API_URL) {
    return process.env.REACT_APP_API_URL;
  }
  if (process.env.NODE_ENV === 'development') {
    return 'http://localhost:5003/api';
  }
  return '/api';
};

export const handleApiError = (error: unknown): { message: string } => {
  if (error instanceof Error) {
    return { message: error.message || 'An unexpected error occurred' };
  }
  return { message: 'An unexpected error occurred' };
};

export const makeApiRequest = async <T = unknown>(
  endpoint: string,
  options: RequestInit = {}
): Promise<{ success: boolean; data?: T; message: string }> => {
  const baseURL = getApiBaseUrl();
  const url = endpoint.startsWith('/') ? `${baseURL}${endpoint}` : `${baseURL}/${endpoint}`;

  if (!navigator.onLine) {
    return { success: false, message: 'You are offline. Please check your internet connection.' };
  }

  try {
    const response = await fetch(url, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    });

    const contentType = response.headers.get('content-type');
    const data = contentType?.includes('application/json') ? await response.json() : {};

    if (!response.ok) {
      return { success: false, message: data.message || `Request failed with status ${response.status}` };
    }

    return { success: true, data: data.data ?? data, message: data.message || 'OK' };
  } catch (error) {
    return { success: false, message: handleApiError(error).message };
  }
};
