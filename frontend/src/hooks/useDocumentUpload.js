// src/hooks/useDocumentUpload.js

import { useMutation } from '@tanstack/react-query';
import { uploadDocument, deleteDocument } from '../apis/documentApi';
import { useToast } from '@/hooks/useToast';

export const useUploadDocument = () => {
  const { success, error } = useToast();

  return useMutation({
    mutationFn: ({ fieldName, documentId, appName, formData }) =>
      uploadDocument(fieldName, documentId, appName, formData),
    onSuccess: (res) => {
      success('Uploaded', 'File uploaded successfully');
    },
    onError: (err) => {
      error('Upload Failed', err?.response?.data?.error || 'Something went wrong');
    }
  });
};

export const useDeleteDocument = () => {
  const { success, error } = useToast();

  return useMutation({
    mutationFn: ({ fieldName, documentId, encodedName, appName }) =>
      deleteDocument(fieldName, documentId, encodedName, appName),
    onSuccess: () => {
      success('Deleted', 'Document removed');
    },
    onError: (err) => {
      error('Delete Failed', err?.response?.data?.error || 'Something went wrong');
    }
  });
};
