import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  checkAuthStatus,
  getProfile,
  loginUser,
  updateAvatar,
  updateProfile,
  checkAuthPermission,
  getConfigParams
} from '@/apis/tenderApi';
import { useToast } from '@/hooks/useToast';

// ✅ Check auth status
export const useAuthStatus = () =>
  useQuery({
    queryKey: ['authStatus'],
    queryFn: () => checkAuthStatus().then((res) => res.data)
  });

export const useGetProfile = () =>
  useQuery({
    queryKey: ['profile'],
    queryFn: getProfile,
    select: (res) => res.data
  });

export const useUpdateProfile = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: updateProfile,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profile'] });
    }
  });
};

export const useUpdateAvatar = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: updateAvatar,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profile'] });
    }
  });
};

export const useCheckPermission = (permission, mode = null) => {
  const permissions = Array.isArray(permission) ? permission.join(',') : permission;
  return useQuery({
    queryKey: ['checkPermission', permissions, mode],
    queryFn: () => checkAuthPermission(permissions, mode).then((res) => res.data),
    enabled: !!permissions,
    staleTime: 1000 * 60 * 5
  });
};

export const useGetConfig = ({ modelName, field, nested = null, enabled = true }) =>
  useQuery({
    queryKey: ['config', modelName, field, nested],
    queryFn: () => getConfigParams({ modelName, field, nested }).then((res) => res.data),
    enabled
  });
