export function getApiBaseUrl(): string {
  if (typeof window !== 'undefined') {
    const custom = localStorage.getItem('sf_api_url');
    if (custom) return custom;

    const host = window.location.hostname;
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:';
    if (host && host !== 'localhost' && host !== '127.0.0.1') {
      return `${protocol}//${host}:8000/api`;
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
