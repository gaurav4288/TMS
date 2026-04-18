import { useLocation } from 'react-router-dom';
import { useMemo } from 'react';

import { DATA_TYPES } from './constants';

export const useQueryParams = () => {
  const { search } = useLocation();
  return useMemo(() => new URLSearchParams(search), [search]);
};

export const convertToSlug = (message) => message.toLowerCase().replace(/ +/g, '-');

export const getCsrfToken = () => {
  try {
    const match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : null;
  } catch (error) {
    console.error('Error extracting CSRF token:', error);
  }
};
export const getAccessToken = () => localStorage.getItem('access_token');

export const getUniqueEntriesFromArray = (arr) =>
  arr.reduce((acc, curr) => {
    if (!acc.includes(curr)) acc = [...acc, curr];
    return acc;
  }, []);

export const sortArrayIgnoringCase = (arr) =>
  arr.sort((a, b) => a.toLowerCase().localeCompare(b.toLowerCase()));

export const getDateFromDateTimeString = (dateTime) => (dateTime ? dateTime.split('T')[0] : '');

export const isDateTimeString = (dateString) => {
  dateString = dateString?.toString();
  return dateString?.includes('T') && !isNaN(Date.parse(dateString));
};

export const formatMessageDate = (timestamp) => {
  const messageDate = new Date(timestamp);
  const now = new Date();

  const isToday = messageDate.toDateString() === now.toDateString();
  const isYesterday = new Date(now - 86400000).toDateString() === messageDate.toDateString();

  const timeString = messageDate.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  if (isToday) {
    return `Today at ${timeString}`;
  } else if (isYesterday) {
    return `Yesterday at ${timeString}`;
  } else {
    const dateString = messageDate.toLocaleDateString([], {
      month: 'short',
      day: 'numeric',
      year: messageDate.getFullYear() !== now.getFullYear() ? 'numeric' : undefined
    });
    return `${dateString} at ${timeString}`;
  }
};

export const getDatatype = (value) => {
  if (Array.isArray(value)) return DATA_TYPES.ARRAY;
  else if (typeof value === DATA_TYPES.OBJECT && value !== null) return DATA_TYPES.OBJECT;
  else if (!isNaN(Date.parse(value))) return DATA_TYPES.DATE;
  else return typeof value;
};

export const MILLISECONDS_IN_A_DAY = 86400000;

export const camelStringToSpaced = (text) =>
  text.replace(/([A-Z])/g, ' $1').replace(/^./, (str) => str.toUpperCase());

export const snakeToPascalCase = (str = '') =>
  str.replace(/(^|_)\w/g, (match) => match.replace(/_/, ' ').toUpperCase());

export const spacedToSnake = (str = '') => str.toLowerCase().replace(/ /g, '_');

export const validateRequired = (value, isUrl = false) => {
  if (isUrl) return !!value && /^(https?|ftp):\/\/[^\s/$.?#].[^\s]*$/i.test(value);
  else if (Array.isArray(value)) return value.length > 0;
  else if (typeof value === DATA_TYPES.OBJECT && value !== null)
    return Object.values(value).length > 0;
  else if (typeof value === DATA_TYPES.STRING) return !!value.trim().length;
  else if (typeof value === DATA_TYPES.NUMBER) return !isNaN(value);
  else if (typeof value === DATA_TYPES.BOOLEAN) return true;
  else return false;
};

export const usernameToName = (username) => {
  return username
    .split('.')
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ');
};

export const convertBase64ToFile = (
  base64String,
  fileName = 'image.png',
  mimeType = 'image/png'
) => {
  // Remove Base64 metadata prefix (if any)
  base64String = base64String.replace(/^data:image\/\w+;base64,/, '');
  const byteCharacters = atob(base64String);

  // Create byte arrays in chunks of 1024 bytes
  // Chunks ensures efficient memory usage and prevents performance issues when handling large files.
  const byteArrays = [];
  for (let offset = 0; offset < byteCharacters.length; offset += 1024) {
    const byteArray = new Uint8Array(Math.min(1024, byteCharacters.length - offset));
    for (let i = 0; i < byteArray.length; i++) {
      byteArray[i] = byteCharacters.charCodeAt(offset + i);
    }
    byteArrays.push(byteArray);
  }
  return new File([new Blob(byteArrays, { type: mimeType })], fileName, { type: mimeType });
};

export const base64ToImageSrc = (str) => `data:image/png;base64,${str}`;

// export const isImageUrl = (url = '') =>
//     typeof url === 'string' &&
//     url.includes('.') &&
//     IMAGE_EXTENSIONS.includes(url.split('.').pop().toLowerCase());

export const hexToRgba = (hex, opacity = 1) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(
    hex.slice(5, 7),
    16
  )}, ${opacity})`;

export const addOpacityToRgb = (rgb, opacity) =>
  rgb.replace('rgb', 'rgba').replace(')', `, ${opacity})`);

export const removeAuxillaryDataFromObject = (data, unnecessaryFields) =>
  Object.fromEntries(Object.entries(data).filter(([key]) => !unnecessaryFields.includes(key)));

// export const getRandomColor = (index) => RANDOM_HEX_COLORS[index % RANDOM_HEX_COLORS.length];

// Encodes JSON to Base64 or decodes Base64 to JSON
export const jsonBase64Codec = (data) =>
  typeof data === 'string'
    ? JSON.parse(decodeURIComponent(atob(data)))
    : btoa(encodeURIComponent(JSON.stringify(data)));

export const urlToFile = async (url, fileName) => {
  const response = await fetch(url);
  const blob = await response.blob();
  return new File([blob], fileName, { type: blob.type });
};

export const convertIntToDateString = (timeInHour) => {
  const hours = Math.floor(timeInHour);
  const minutes = Math.floor((timeInHour - hours) * 60);
  const seconds = Math.floor(((timeInHour - hours) * 60 - minutes) * 60);

  return `${hours.toString()}:${minutes.toString().padStart(2, '0')}:${seconds
    .toString()
    .padStart(2, '0')}`;
};
