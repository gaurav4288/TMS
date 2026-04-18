import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export const getCsrfToken = () => {
  try {
    const match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : null;
  } catch (error) {
    console.error('Error extracting CSRF token:', error);
  }
};

export const normalizeParams = (params) => {
  return {
    search: params.search || '',

    // convert filter/sort arrays to JSON string only if they exist
    filters: params.filters?.length ? JSON.stringify(params.filters) : undefined,
    sort: params.sort?.length ? JSON.stringify(params.sort) : undefined,

    page: params.page || 1,
    rows_per_page: params.rows_per_page || 10
  };
};

// utils/mindmapParser.js
export function normalizeMindmap(node) {
  if (typeof node === 'string') {
    return { name: node, children: [] };
  }

  return {
    name: node.name,
    children: node.value ? node.value.map(normalizeMindmap) : []
  };
}
