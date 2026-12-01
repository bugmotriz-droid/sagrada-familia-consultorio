export function getApiBaseUrl(): string {
  if (typeof window !== 'undefined') {
    const custom = localStorage.getItem('sf_api_url');
    if (custom) return custom;

    const port = window.location.port;
    const host = window.location.hostname;
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:';

    if (port === '4200' || port === '8100') {
      return `${protocol}//${host}:8000/api`;
    }

    if (protocol === 'https:') {
      return '/api';
    }
  }
  return 'http://localhost:8000/api';
}

export const environment = {
  production: false,
  get apiUrl(): string {
    return getApiBaseUrl();
  }
};
