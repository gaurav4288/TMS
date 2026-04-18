// src/apis/documentApi.js
import api from './axiosInstance';

// Upload document (multipart)
export const uploadDocument = (fieldName, documentId, appName, formData) => {
  const url = `internal_services/upload_documents_to_local/${appName}/${fieldName}/${documentId}/`;
  return api.post(url, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

// Delete document
export const deleteDocument = (fieldName, documentId, encodedName, appName) => {
  const url = `internal_services/delete_documents_from_local/${appName}/${fieldName}/${documentId}/${encodedName}/`;
  return api.delete(url);
};
