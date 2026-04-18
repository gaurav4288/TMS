// ============================================
// FILE: src/hooks/useDynamicFormValidation.js
// ============================================

import * as z from 'zod';

/**
 * Create validation schema for a single field based on type and required flag
 */
const createFieldValueSchema = (field, validationType) => {
  const baseField = {
    value: z.any().nullable().optional()
  };

  // For 'save' action, skip all validation
  if (validationType === 'save') {
    return z.object(baseField);
  }

  // For 'submit', 'reject', 'send_back' - apply validation based on field metadata
  return z.object(baseField).superRefine((data, ctx) => {
    // Only validate required fields on submit
    if (!field.required) {
      return;
    }

    const value = data.value;

    switch (field.type) {
      case 'text':
      case 'textarea':
        if (!value || value.trim() === '') {
          ctx.addIssue({
            path: ['value'],
            message: `${field.label} is required`,
            code: z.ZodIssueCode.custom
          });
        }
        break;

      case 'number':
        if (value === null || value === undefined || value === '' || value === 0) {
          ctx.addIssue({
            path: ['value'],
            message: `${field.label} is required`,
            code: z.ZodIssueCode.custom
          });
        }
        break;

      case 'select':
        if (!value || value === '') {
          ctx.addIssue({
            path: ['value'],
            message: `Please select ${field.label}`,
            code: z.ZodIssueCode.custom
          });
        }
        break;

      case 'date':
      case 'datetime':
        if (!value || value === '') {
          ctx.addIssue({
            path: ['value'],
            message: `${field.label} is required`,
            code: z.ZodIssueCode.custom
          });
        }
        break;

      case 'checkbox':
        if (typeof value !== 'boolean') {
          ctx.addIssue({
            path: ['value'],
            message: `${field.label} must be boolean`,
            code: z.ZodIssueCode.custom
          });
        }
        break;

      case 'file':
        if (!Array.isArray(value) || value.length === 0) {
          ctx.addIssue({
            path: ['value'],
            message: `${field.label} is required`,
            code: z.ZodIssueCode.custom
          });
        }
        break;

      default:
        if (!value) {
          ctx.addIssue({
            path: ['value'],
            message: `${field.label} is required`,
            code: z.ZodIssueCode.custom
          });
        }
    }
  });
};

/**
 * Recursively create validation schema for fields with children
 */
const createFieldSchema = (field, validationType, path = []) => {
  const fieldSchema = createFieldValueSchema(field, validationType);

  const hasChildren = field.children && field.children.length > 0;

  // If no children → normal field, return simple schema
  if (!hasChildren) return fieldSchema;

  return z
    .object({
      value: z.any().nullable().optional(),
      children: z.array(z.any()).optional()
    })
    .superRefine((data, ctx) => {
      const checkboxValue = data.value; // true/false for checkboxes

      // ⭐ VALIDATE CHILDREN ONLY IF:
      // 1) Parent is checkbox AND value === true
      // 2) OR parent type is NOT checkbox (normal group)
      const shouldCheckChildren = field.type === 'checkbox' ? checkboxValue === true : true;

      if (!shouldCheckChildren) return; // skip all nested validation

      // Now validate every child
      data.children?.forEach((childValue, childIndex) => {
        const childMeta = field.children[childIndex];
        if (!childMeta) return;

        const childSchema = createFieldSchema(childMeta, validationType, [
          ...path,
          'children',
          childIndex
        ]);

        const result = childSchema.safeParse(childValue);
        if (!result.success) {
          result.error.issues.forEach((issue) => {
            ctx.addIssue({
              ...issue,
              path: ['children', childIndex, ...issue.path]
            });
          });
        }
      });
    });
};

/**
 * Create dynamic form schema based on stage metadata and validation type
 */
export const createDynamicFormSchema = (stageMeta, validationType = 'submit') => {
  if (!stageMeta || !stageMeta.fields) {
    return z.object({
      fields: z.array(z.any())
    });
  }

  // For 'save' action, create minimal schema with no validation
  if (validationType === 'save') {
    return z.object({
      fields: z.array(z.any())
    });
  }

  // For 'submit', 'reject', 'send_back' - create full validation schema
  return z.object({
    fields: z.array(z.any()).superRefine((fields, ctx) => {
      if (!Array.isArray(fields)) return;

      fields.forEach((field, index) => {
        const fieldMeta = stageMeta.fields[index];
        if (!fieldMeta) return;

        const fieldSchema = createFieldSchema(fieldMeta, validationType, [index]);
        const result = fieldSchema.safeParse(field);

        if (!result.success) {
          result.error.issues.forEach((issue) => {
            ctx.addIssue({
              ...issue,
              path: [index, ...issue.path]
            });
          });
        }
      });
    })
  });
};

/**
 * Hook for dynamic form validation
 */
export const useDynamicFormValidation = () => {
  const validateForm = (stageMeta, validationType = 'submit') => {
    return createDynamicFormSchema(stageMeta, validationType);
  };

  return { validateForm };
};
