import { useEffect } from 'react';
import { FormProvider, useForm } from 'react-hook-form';
import { Trash2, Save, Link2 } from 'lucide-react';

import FieldBlock from './FieldBlock';
import AddFieldInline from '@/components/tms/AddFieldInline';
import { Button } from '@/components/ui/button';

import {
  useGetSharedFieldById,
  useAddSharedFieldInternal,
  useDeleteSharedFieldInternal,
  useSaveSharedFieldData,
  useUpdateTenderStage
} from '@/hooks/useTender';
import { useToast } from '@/hooks/useToast';
import { ActionAlert } from '../common/ActionAlert';

/* ------------------------------------------------------
   SHARED FIELD CARD
------------------------------------------------------ */
export default function SharedFieldCard({
  field,
  tenderId,
  stageKey,
  disabled,
  deleteable = false
}) {
  if (!field?.shared_id) return null;
  const toast = useToast();

  const sharedId = field.shared_id;
  const label = field.label;

  const methods = useForm({ defaultValues: { fields: [] } });
  const { reset, getValues } = methods;

  /* ------------------------------------------------------
     QUERIES
  ------------------------------------------------------ */
  const { data, isLoading } = useGetSharedFieldById(sharedId, {
    enabled: !!sharedId
  });

  /* ------------------------------------------------------
     MUTATIONS (STANDARD PATTERN)
  ------------------------------------------------------ */
  const { mutate: addInternalField } = useAddSharedFieldInternal();

  const { mutate: deleteInternalField } = useDeleteSharedFieldInternal();

  const { mutate: updateSharedField, isLoading: isSaving } = useSaveSharedFieldData();

  const { mutate: updateTenderStage } = useUpdateTenderStage();

  /* ------------------------------------------------------
     SYNC API → RHF
  ------------------------------------------------------ */
  useEffect(() => {
    if (!data) return;
    reset({ fields: data.stage_data || [] });
  }, [data, reset]);

  /* ------------------------------------------------------
     ADD / DELETE INTERNAL FIELD
  ------------------------------------------------------ */
  const handleAddField = (action, path, newField) => {
    if (action === 'delete') {
      deleteInternalField(
        {
          id: sharedId,
          data: { field_path: path }
        },
        {
          onSuccess: () => {
            toast.success('Field deleted successfully');
          },
          onError: () => {
            toast.error('Failed to delete field');
          }
        }
      );
      return;
    }

    if (action === 'add') {
      addInternalField(
        {
          id: sharedId,
          data: {
            new_field: newField,
            field_path: path
          }
        },
        {
          onSuccess: () => {
            toast.success('Field added successfully');
          },
          onError: () => {
            toast.error('Failed to add field');
          }
        }
      );
    }
  };

  /* ------------------------------------------------------
     FLATTEN RHF → BACKEND FORMAT
  ------------------------------------------------------ */
  const flatten = (fields, base = 'fields', out = {}) => {
    fields.forEach((f, i) => {
      const path = `${base}[${i}]`;

      if ('value' in f) {
        out[`${path}.value`] = f.value;
      }

      if (f.children?.length) {
        flatten(f.children, `${path}.children`, out);
      }
    });
    return out;
  };

  /* ------------------------------------------------------
     MANUAL SAVE
  ------------------------------------------------------ */
  const handleSave = () => {
    const values = getValues();
    const payload = flatten(values.fields);

    updateSharedField(
      {
        id: sharedId,
        data: { data: payload }
      },
      {
        onSuccess: () => {
          toast.success('Shared field saved successfully');
        },
        onError: () => {
          toast.error('Failed to save shared field');
        }
      }
    );
  };

  /* ------------------------------------------------------
     AUTO SAVE (FILE UPLOAD ETC.)
  ------------------------------------------------------ */
  const handleAutoSave = (fieldPath, value) => {
    updateSharedField(
      {
        id: sharedId,
        data: {
          data: {
            [fieldPath]: value
          }
        }
      },
      {
        onSuccess: () => {
          toast.success('Changes saved');
        },
        onError: () => {
          toast.error('Auto save failed');
        }
      }
    );
  };

  /* ------------------------------------------------------
     DELETE SHARED FIELD (TENDER LEVEL)
  ------------------------------------------------------ */
  const handleDeleteShared = () => {
    updateTenderStage(
      {
        id: tenderId,
        data: {
          action_type: 'delete_shared_field',
          stage_key: stageKey,
          shared_id: sharedId
        }
      },
      {
        onSuccess: () => {
          toast.success('Shared field deleted successfully');
        },
        onError: () => {
          toast.error('Failed to delete shared field');
        }
      }
    );
  };

  /* ------------------------------------------------------
     RENDER
  ------------------------------------------------------ */
  if (isLoading) {
    return (
      <div className="p-4 rounded-lg border bg-gray-50 text-sm text-gray-500">
        Loading shared field…
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-4 space-y-4">
      {/* HEADER */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-indigo-800 font-semibold">
          <Link2 size={16} />
          Shared Field: {label}
        </div>

        {!disabled && deleteable && (
          <ActionAlert
            title="Delete shared field?"
            description="This shared field will be removed from all stages and tenders. This action cannot be undone."
            confirmText="Delete"
            variant="destructive"
            onConfirm={handleDeleteShared}>
            <Button
              variant="outline"
              size="icon"
              className="border-red-200 text-red-500 hover:bg-red-500 hover:text-white"
              title="Delete shared field">
              <Trash2 size={14} />
            </Button>
          </ActionAlert>
        )}
      </div>

      {/* INTERNAL FORM */}
      <FormProvider {...methods}>
        {(!data?.form_metadata || data.form_metadata.length === 0) && (
          <div className="text-sm text-gray-500 italic">No internal fields yet.</div>
        )}

        {data?.form_metadata?.map((f, index) => (
          <FieldBlock
            key={index}
            field={f}
            index={index}
            parentIndexPath=""
            disabled={disabled}
            isSupervisor
            onAutoSave={handleAutoSave}
            onAddField={handleAddField}
            documentId={tenderId}
            appName="shared_field"
            indent={0}
          />
        ))}

        {!disabled && (
          <div className="pt-3 border-t border-dashed border-indigo-300">
            <AddFieldInline path="fields" onAddField={handleAddField} />
          </div>
        )}
      </FormProvider>

      {/* ACTIONS */}
      {!disabled && (
        <div className="flex justify-end gap-3 pt-2">
          <Button variant="outline" size="sm" onClick={handleSave} disabled={isSaving}>
            <Save size={14} className="mr-1" />
            Save Shared Field
          </Button>
        </div>
      )}
    </div>
  );
}
