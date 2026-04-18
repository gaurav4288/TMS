import api from './axiosInstance';

// Create Tender
export const createTender = (payload) => api.post('tender_management_system/tenders/', payload);

export const getTenders = (queryString) =>
  api.get(`tender_management_system/tenders/?${queryString}`);

// Get Tender by ID
export const getTenderById = (id) => api.get(`tender_management_system/tenders/${id}/`);

// Update stage (specific form)
export const updateTenderStage = (id, data) =>
  api.patch(`tender_management_system/tenders/${id}/update_stage/`, data);

export const updateStageDeadline = (id, data) =>
  api.patch(`tender_management_system/tenders/${id}/update_stage_deadline/`, data);

// 🔹 Optionally fetch only active stages
export const getActiveStages = (id) =>
  api.get(`tender_management_system/tenders/${id}/active_stages/`);

// Upload a file
export const uploadTenderFile = (id, formData) =>
  api.post(`tender_management_system/tenders/${id}/upload_file/`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });

// GET profile
export const getProfile = () => api.get('auth/profile/');

// UPDATE profile (text fields)
export const updateProfile = (payload) => api.put('auth/profile/', payload);

// UPDATE avatar
export const updateAvatar = (formData) =>
  api.post('auth/profile/avatar/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });

export const checkAuthStatus = () => api.get(`auth/check-auth/`);

export const checkAuthPermission = (permissions, mode) =>
  api.get(`auth/check-auth-permission/`, {
    params: {
      permissions,
      ...(mode && { mode })
    }
  });

export const getConfigParams = ({ modelName, field, nested = null }) =>
  api.get(`internal_services/config/get_config_params/`, {
    params: {
      config_name: modelName,
      config_field: field,
      ...(nested && { nested })
    }
  });

// ✅ Login User
export const loginUser = (payload) => api.post(`auth/login/`, payload);

// ✅ Logout User
export const logoutUser = () => api.post(`auth/logout_view/`);

export const getTendersByDoc = (queryString) =>
  api.get(`document_data_bot/tenders/?${queryString}`);

export const getTenderDetailById = (id) => api.get(`document_data_bot/tenders/${id}/`);

export const updateTenderDetail = (id, data) => api.patch(`document_data_bot/tenders/${id}/`, data);
export const generateMindmap = (id, data) =>
  api.post(`document_data_bot/tenders/${id}/generate_mindmap/`);

export const createTenderByDoc = (payload) => api.post('document_data_bot/tenders/', payload);

// 🔹 Get shared field by ID
export const getSharedFieldById = (id) => api.get(`tender_management_system/shared-fields/${id}/`);

// 🔹 Add internal field
export const addSharedFieldInternal = (id, payload) =>
  api.post(`tender_management_system/shared-fields/${id}/add_field/`, payload);

// 🔹 Delete internal field
export const deleteSharedFieldInternal = (id, payload) =>
  api.delete(`tender_management_system/shared-fields/${id}/delete_field/`, {
    data: payload
  });

// 🔹 Save shared field data
export const saveSharedFieldData = (id, payload) =>
  api.patch(`tender_management_system/shared-fields/${id}/save_data/`, payload);
