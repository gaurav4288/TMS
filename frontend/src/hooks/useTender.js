import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  createTender,
  createTenderByDoc,
  generateMindmap,
  getTenderById,
  getTenderDetailById,
  getTenders,
  getTendersByDoc,
  updateTenderDetail,
  updateTenderStage,
  getSharedFieldById,
  addSharedFieldInternal,
  deleteSharedFieldInternal,
  saveSharedFieldData
} from '../apis/tenderApi';

export const useGetAllTender = (queryString) => {
  return useQuery({
    // include the serialized query string in the key so a change triggers
    // a new fetch instead of reusing cached data from a previous filter/page
    queryKey: ['accepted_tenders', queryString],
    queryFn: () => getTenders(queryString).then((res) => res.data),
    keepPreviousData: true
  });
};

export const useGetTenderById = (id) => {
  return useQuery({
    queryKey: ['accepted_tenders_fill', id],
    queryFn: () => getTenderById(id).then((res) => res.data),
    enabled: !!id
  });
};

// ✅ Create tender mutation
export const useCreateTender = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: createTender,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['accepted_tenders'] });
    }
  });
};

// ✅ Update tender stage mutation
export const useUpdateTenderStage = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }) => updateTenderStage(id, data).then((res) => res.data),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['accepted_tenders_fill', variables.id] });
      queryClient.invalidateQueries({ queryKey: ['accepted_tenders'] });
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
    }
  });
};

/* ------------------------------------------------------
   FETCH SHARED FIELD
------------------------------------------------------ */
export const useGetSharedFieldById = (id) => {
  return useQuery({
    queryKey: ['shared_field', id],
    queryFn: () => getSharedFieldById(id).then((res) => res.data),
    enabled: !!id
  });
};

/* ------------------------------------------------------
   ADD INTERNAL FIELD
------------------------------------------------------ */
export const useAddSharedFieldInternal = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }) => addSharedFieldInternal(id, data),
    onSuccess: (_res, variables) => {
      queryClient.invalidateQueries({
        queryKey: ['shared_field', variables.id]
      });
    }
  });
};

/* ------------------------------------------------------
   DELETE INTERNAL FIELD
------------------------------------------------------ */
export const useDeleteSharedFieldInternal = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }) => deleteSharedFieldInternal(id, data),
    onSuccess: (_res, variables) => {
      queryClient.invalidateQueries({
        queryKey: ['shared_field', variables.id]
      });
    }
  });
};

/* ------------------------------------------------------
   SAVE SHARED FIELD DATA
------------------------------------------------------ */
export const useSaveSharedFieldData = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }) => saveSharedFieldData(id, data),
    onSuccess: (_res, variables) => {
      queryClient.invalidateQueries({
        queryKey: ['shared_field', variables.id]
      });
    }
  });
};


export const useGetAllTenderByDoc = (queryString) => {
  return useQuery({
    queryKey: ['doc_tenders', queryString],
    queryFn: () => getTendersByDoc(queryString).then((res) => res.data),
    keepPreviousData: true
  });
};

export const useGetTenderDetailById = (id) => {
  return useQuery({
    queryKey: ['tender_detail', id],
    queryFn: () => getTenderDetailById(id).then((res) => res.data),
    enabled: !!id
  });
};

export const useUpdateTenderDetail = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }) => updateTenderDetail(id, data).then((res) => res.data),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['tender_detail', variables.id] });
    }
  });
};

export const useGenerateMindMap = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id }) => generateMindmap(id).then((res) => res.data),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['tender_detail', variables.id] });
    }
  });
};

export const useCreateTenderByDoc = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: createTenderByDoc,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['doc_tenders'] });
    }
  });
};

