import { z } from 'zod';

/* =============================
   EXISTING CREATE TENDER SCHEMA
============================= */

export const TenderSchema = z
  .object({
    /* ================= BASIC ================= */
    title: z.string().min(2, 'Title is required'),
    tender_number: z.string().min(1, 'Tender number is required'),
    issuing_body: z.string().optional(),
    source_portal: z.string().min(2, 'Source portal is required'),

    /* ================= LOCATION ================= */
    location: z
      .object({
        address: z.string().optional(),
        state: z.string().optional(),
        pincode: z.string().optional()
      })
      .superRefine((val, ctx) => {
        if (!val.address || val.address.length < 3) {
          ctx.addIssue({
            path: [],
            message: 'Please fill address in location'
          });
          return;
        }

        if (!val.state || val.state.length < 2) {
          ctx.addIssue({
            path: [],
            message: 'Please fill state in location'
          });
          return;
        }

        if (!val.pincode || !/^[0-9]{6}$/.test(val.pincode)) {
          ctx.addIssue({
            path: [],
            message: 'Please fill valid pincode in location'
          });
        }
      }),

    location_of_delivery: z.string().optional(),

    /* ================= DATES ================= */
    opening_date: z.string().min(1, 'Opening date is required'),
    closing_date: z.string().min(1, 'Closing date is required'),

    /* ================= FINANCIAL ================= */
    emd_value: z.coerce
      .number({
        required_error: 'EMD value is required',
        invalid_type_error: 'EMD must be a number'
      })
      .positive('EMD must be greater than 0'),

    tender_value: z.coerce
      .number({
        required_error: 'Tender value is required',
        invalid_type_error: 'Tender must be a number'
      })
      .positive('Tender value must be greater than 0'),

    minimum_turnover: z.string().optional(),
    year_of_experience: z.coerce.number().optional(),
    profitability_bidder: z.string().optional(),
    other_financial_criteria: z.string().optional(),

    /* ================= ELIGIBILITY ================= */
    eligibility: z.string().min(1, 'Eligibility is required'),
    past_performance: z.string().optional(),

    oem_collaboration: z.boolean().optional(),
    data_points_oem: z.string().optional(),

    /* ================= FLAGS ================= */
    msme_startup_exemption: z.boolean().optional(),
    mii_preference: z.boolean().optional(),
    cash_rich: z.boolean().optional(),
    existing_supply_chain: z.boolean().optional(),
    value_derived_through_emd: z.boolean().optional(),

    /* ================= OPS ================= */
    documents_required: z.string().optional(),
    payment_terms: z.string().optional(),
    supply: z.string().optional(),
    installation: z.string().optional(),
    maintainance: z.string().optional(),
    service: z.string().optional(),
    pre_bid_meeting_details: z.string().optional(),
    key_next_step: z.string().optional()
  })
  .superRefine((data, ctx) => {
    /* ===== DATE ORDER (SAFE VERSION) ===== */
    if (data.opening_date && data.closing_date) {
      const open = new Date(data.opening_date);
      const close = new Date(data.closing_date);

      if (!isNaN(open.getTime()) && !isNaN(close.getTime()) && open >= close) {
        ctx.addIssue({
          path: ['closing_date'],
          message: 'Closing date must be after opening date'
        });
      }
    }

    /* ===== OEM DEPENDENCY ===== */
    if (data.oem_collaboration && !data.data_points_oem) {
      ctx.addIssue({
        path: ['data_points_oem'],
        message: 'OEM data is required when OEM collaboration is enabled'
      });
    }
  });

/* ==========================================
   ⭐ NEW: DYNAMIC STAGE VALIDATION BUILDER
   Use for Tender Details form only
========================================== */
export const buildStageValidationSchema = (fields) => {
  const shape = {};

  fields.forEach((f, index) => {
    const basePath = `fields.${index}.value`;

    // ---- TYPE HANDLING ----
    if (f.type === 'checkbox') {
      let validator = z.boolean();
      if (f.required) validator = validator.refine((v) => v === true, `${f.label} must be checked`);

      shape[basePath] = validator;
    } else if (f.type === 'number') {
      let validator = z.number({ invalid_type_error: `${f.label} must be a number` }).nullable();

      if (f.required) validator = validator.refine((v) => v !== null, `${f.label} is required`);

      shape[basePath] = validator;
    } else if (f.type === 'textarea' || f.type === 'text') {
      let validator = z.string();
      if (f.required) validator = validator.min(1, `${f.label} is required`);
      shape[basePath] = validator;
    } else if (f.type === 'file') {
      let validator = z.any();
      if (f.required)
        validator = validator.refine((v) => v && v !== null, `${f.label} is required`);
      shape[basePath] = validator;
    }

    // ---- CHILDREN SUPPORT ----
    if (Array.isArray(f.children)) {
      f.children.forEach((child, cIndex) => {
        const childPath = `fields.${index}.children.${cIndex}.value`;

        let childValidator = z.any();
        if (child.required) childValidator = z.string().min(1, `${child.label} is required`);

        shape[childPath] = childValidator;
      });
    }
  });

  return z.object(shape);
};
