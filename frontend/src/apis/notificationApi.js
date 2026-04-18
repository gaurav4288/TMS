// src/apis/notificationApi.js
import api from './axiosInstance';

export const getUserNotifications = () => api.get('internal_services/notifications/');

export const markNotificationAsRead = (id) => api.post('internal_services/notifications/', { id });
