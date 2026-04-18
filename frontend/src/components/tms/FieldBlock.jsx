// src/components/tms/FieldBlock.jsx
import React from 'react';
import { useFormContext } from 'react-hook-form';
import DocumentUpload from '@/components/tms/DocumentUpload';
import AddFieldInline from '@/components/tms/AddFieldInline';
import { Checkbox } from '@/components/ui/checkbox';
import { Trash2, AlertCircle } from 'lucide-react';
import FormFieldRenderer from './FormFieldRenderer';
import { Button } from '../ui/button';
import { ActionAlert } from '../common/ActionAlert';

/**
 * FieldRenderer
 * - Uses RHF context
 * - Handles file / checkbox special UI wiring
 */
function FieldRenderer({
  field,
  indexPath,
  disabled,
  documentId,
  appName,
  onAutoSave,
  isSupervisor,
  onAddField,
  hasError
}) {
  const { register, setValue, watch, clearErrors } = useFormContext();

  // Safe watch: if indexPath is invalid, watch will return undefined; we still register below
  const value = watch?.(indexPath + '.value');

  // register the value so RHF knows about it (important)
  const baseReg = register(indexPath + '.value');

  const rhfField = {
    ...baseReg,
    value,
    onChange: (e) => {
      const newVal = e?.target?.value ?? e;

      // let RHF handle change (validation / dirty)
      baseReg.onChange?.(e);

      // keep our own value update for non-standard inputs
      setValue(indexPath + '.value', newVal, {
        shouldDirty: true
      });

      clearErrors(indexPath + '.value');
    }
  };

  // FILE FIELD: use override component (DocumentUpload)
  if (field.type === 'file') {
    return (
      <div className={hasError ? 'ring-2 ring-red-200 rounded-lg' : ''}>
        <FormFieldRenderer
          type="file"
          field={rhfField}
          disabled={disabled}
          label={field.label}
          overrideFileComponent={() => (
            <DocumentUpload
              fieldName={indexPath + '.value'}
              value={Array.isArray(value) ? value : []}
              disabled={disabled}
              label={field.label}
              documentId={documentId}
              appName={appName}
              onAutoSave={onAutoSave}
              onChange={(files) => {
                setValue(indexPath + '.value', files, { shouldDirty: true });
                clearErrors(indexPath + '.value');
              }}
            />
          )}
        />
      </div>
    );
  }

  // CHECKBOX: special card UI with nested clearing
  if (field.type === 'checkbox') {
    return (
      <FormFieldRenderer
        type="checkbox"
        disabled={disabled}
        label={field.label}
        field={{
          value: !!value,
          onChange: (checked) => {
            setValue(indexPath + '.value', checked, { shouldDirty: true });
            clearErrors(indexPath + '.value');

            if (!checked && field.children?.length > 0) {
              const clearRecursive = (children, base) => {
                children.forEach((child, i) => {
                  const childPath = `${base}.children[${i}]`;
                  const vPath = `${childPath}.value`;

                  if (child.type === 'checkbox') {
                    setValue(vPath, false, { shouldDirty: true });
                  } else if (child.type === 'file') {
                    setValue(vPath, [], { shouldDirty: true });
                  } else {
                    setValue(vPath, null, { shouldDirty: true });
                  }

                  if (child.children?.length > 0) {
                    clearRecursive(child.children, childPath);
                  }
                });
              };
              clearRecursive(field.children, indexPath);
            }
          }
        }}
        overrideCheckboxComponent={() => (
          <div
            className={`relative overflow-hidden rounded-lg border ${
              hasError ? 'border-red-300 ring-2 ring-red-100' : 'border-blue-100'
            } bg-gradient-to-r from-blue-50 via-indigo-50 to-purple-50 shadow-sm px-3 py-3 flex items-center justify-between gap-3`}>
            <div className="flex items-center gap-3">
              <Checkbox
                checked={!!value}
                disabled={disabled}
                onCheckedChange={(checked) => {
                  setValue(indexPath + '.value', checked, { shouldDirty: true });
                  clearErrors(indexPath + '.value');

                  if (!checked && field.children?.length > 0) {
                    const clearRecursive = (children, base) => {
                      children.forEach((child, i) => {
                        const childPath = `${base}.children[${i}]`;
                        const vPath = `${childPath}.value`;

                        if (child.type === 'checkbox') {
                          setValue(vPath, false, { shouldDirty: true });
                        } else if (child.type === 'file') {
                          setValue(vPath, [], { shouldDirty: true });
                        } else {
                          setValue(vPath, null, { shouldDirty: true });
                        }

                        if (child.children?.length > 0) {
                          clearRecursive(child.children, childPath);
                        }
                      });
                    };
                    clearRecursive(field.children, indexPath);
                  }
                }}
                className="h-5 w-5 border-2 data-[state=checked]:bg-blue-600"
              />

              <span className="font-medium text-gray-800 select-none text-sm">{field.label}</span>
            </div>

            <div className="flex items-center gap-2">
              {field.children?.length > 0 && (
                <span className="text-[11px] font-medium px-2 py-0.5 bg-white/70 rounded-full text-blue-700">
                  {field.children.length} nested {field.children.length === 1 ? 'field' : 'fields'}
                </span>
              )}

              {field.origin === 'dynamic' && isSupervisor && !disabled && (
                <ActionAlert
                  title="Delete field?"
                  description="This field and all nested fields will be removed."
                  confirmText="Delete"
                  variant="destructive"
                  onConfirm={() => onAddField?.('delete', indexPath, field)}>
                  <Button
                    variant="outline"
                    size="icon"
                    className="border-red-200 text-red-500 hover:bg-red-500 hover:text-white">
                    <Trash2 size={13} />
                  </Button>
                </ActionAlert>
              )}
            </div>
          </div>
        )}
      />
    );
  }

  // DEFAULT: use FormFieldRenderer for other types
  return (
    <FormFieldRenderer
      type={field.type}
      field={rhfField}
      disabled={disabled}
      label={field.label}
      options={field.choices}
      placeholder={field.placeholder}
      hasError={hasError}
    />
  );
}

/**
 * FieldBlock (recursive)
 * - Pure rendering of a single field and its children
 * - Reusable in DynamicForm and SharedFieldCard
 */
export default function FieldBlock({
  field,
  index = 0,
  parentIndexPath = '',
  stageKey,
  disabled = false,
  isSupervisor = false,
  onAutoSave,
  onAddField,
  documentId,
  appName,
  indent = 0
}) {
  const indexPath =
    parentIndexPath === '' ? `fields[${index}]` : `${parentIndexPath}.children[${index}]`;

  const metadataPath =
    parentIndexPath === ''
      ? `fields[${index}].children`
      : `${parentIndexPath}.children[${index}].children`;

  const {
    watch,
    formState: { errors }
  } = useFormContext();

  const isChecked = watch?.(indexPath + '.value');

  // Helper to retrieve nested error object
  const getNestedError = (path) => {
    const keys = path.split(/[\[\]\.]+/).filter(Boolean);
    let error = errors;

    for (const key of keys) {
      if (!error?.[key]) return null;
      error = error[key];
    }
    return error;
  };

  const fieldError = getNestedError(indexPath + '.value');
  const isNested = indent > 0;

  return (
    <div
      className={`mb-4 ${isNested ? 'ml-4' : ''}`}
      style={{ animation: 'slideIn 0.3s cubic-bezier(0.16, 1, 0.3, 1)' }}>
      <div className={isNested ? 'relative' : ''}>
        {isNested && (
          <div className="absolute left-0 top-1 bottom-1 w-[2px] bg-gradient-to-b from-blue-400 via-indigo-400 to-purple-400 rounded-full" />
        )}

        <div className={isNested ? 'pl-4 border-l border-slate-200/70' : ''}>
          {/* label */}
          {field.type !== 'checkbox' && (
            <div className="flex items-center justify-between mb-2">
              <label className="flex items-center gap-1.5 text-[13px] font-semibold text-gray-800">
                {field.label}
                {field.required && <span className="text-red-500">*</span>}
              </label>

              {field.origin === 'dynamic' && isSupervisor && !disabled && (
                <ActionAlert
                  title="Delete field?"
                  description="This field and all nested fields will be removed."
                  confirmText="Delete"
                  variant="destructive"
                  onConfirm={() => onAddField?.('delete', indexPath, field)}>
                  <Button
                    variant="outline"
                    size="icon"
                    className="border-red-200 text-red-500 hover:bg-red-500 hover:text-white">
                    <Trash2 size={13} />
                  </Button>
                </ActionAlert>
              )}
            </div>
          )}

          {/* actual field */}
          <div className={fieldError ? 'error-shake' : ''}>
            <FieldRenderer
              field={field}
              indexPath={indexPath}
              disabled={disabled}
              documentId={documentId}
              appName={appName}
              isSupervisor={isSupervisor}
              onAutoSave={onAutoSave}
              onAddField={onAddField}
              hasError={!!fieldError}
            />
          </div>

          {/* error message */}
          {fieldError && (
            <div className="mt-2 flex items-start gap-2 text-red-600 text-xs bg-red-50 border border-red-200 rounded-md px-3 py-2 animate-fadeIn">
              <AlertCircle size={14} className="mt-0.5 flex-shrink-0" />
              <span className="font-medium">
                {fieldError.message || `${field.label} is required`}
              </span>
            </div>
          )}

          {/* children recursion */}
          {field.children?.length > 0 && (field.type !== 'checkbox' || isChecked) && (
            <div className="mt-3 space-y-3">
              {field.children.map((child, childIndex) => (
                <FieldBlock
                  key={childIndex}
                  field={child}
                  index={childIndex}
                  parentIndexPath={indexPath}
                  stageKey={stageKey}
                  disabled={disabled}
                  isSupervisor={isSupervisor}
                  onAutoSave={onAutoSave}
                  onAddField={onAddField}
                  documentId={documentId}
                  appName={appName}
                  indent={indent + 1}
                />
              ))}
            </div>
          )}

          {/* add child under checkbox */}
          {field.type === 'checkbox' && isSupervisor && !disabled && (
            <div className="ml-4 mt-3">
              <AddFieldInline path={metadataPath} onAddField={onAddField} small />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
