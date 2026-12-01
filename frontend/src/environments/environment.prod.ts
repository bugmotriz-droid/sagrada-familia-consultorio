export function getApiBaseUrl(): string {
  if (typeof window !== 'undefined') {
    const custom = localStorage.getItem('sf_api_url');
    if (custom && !(window.location.protocol === 'https:' && (custom.startsWith('http://') || custom.includes(':8000')))) {
      return custom;
    }

    const port = window.location.port;
    const host = window.location.hostname;
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:';

    // Solo redirigir al puerto 8000 si corre en dev server Angular/Ionic
    if (port === '4200' || port === '8100') {
      return `${protocol}//${host}:8000/api`;
    }

    // En producción (Render HTTPS o standalone FastAPI) el API vive en el mismo origen
    return '/api';
  }
  return '/api';
}

export const environment = {
  production: true,
  get apiUrl(): string {
    return getApiBaseUrl();
  }
};
