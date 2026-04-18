// src/hooks/useNotifications.js
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getUserNotifications, markNotificationAsRead } from '@/apis/notificationApi';
import { useToast } from '@/hooks/useToast';

export const useNotifications = () => {
  return useQuery({
    queryKey: ['notifications'],
    queryFn: getUserNotifications,
    select: (res) => res.data || []
  });
};

export const useMarkAsRead = () => {
  const queryClient = useQueryClient();
  const toast = useToast();

  return useMutation({
    mutationFn: markNotificationAsRead,
    onSuccess: () => {
      queryClient.invalidateQueries(['notifications']);
    },
    onError: () => {
      toast.error('Failed', 'Could not mark notification as read.');
    }
  });
};
