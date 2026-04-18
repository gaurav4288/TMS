// src/components/tms/FormFieldRenderer.jsx

import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Checkbox } from '@/components/ui/checkbox';
import { Calendar, Hash, FileText, List, Upload } from 'lucide-react';
import AddressIndiaField from '../ui/address-india-field';
import SharedFieldCard from './SharedFieldCard';

export default function FormFieldRenderer({
  type,
  field,
  disabled = false,
  label = '',
  options = [],
  placeholder,
  icon = null,
  overrideFileComponent = null,
  overrideCheckboxComponent = null,
  hasError = false // NEW: Error flag
}) {
  const DefaultIcons = {
    text: FileText,
    number: Hash,
    date: Calendar,
    datetime: Calendar,
    select: List,
    file: Upload
  };

  const IconToUse = icon || DefaultIcons[type];
  // Base input styles with error state
  const inputClassName =
    'w-full px-3 py-2.5 rounded-lg border transition-all outline-none text-sm ' +
    'disabled:bg-gray-100 disabled:text-gray-500 disabled:border-gray-200 ' +
    (hasError
      ? 'border-red-400 ring-2 ring-red-100 focus:border-red-500 focus:ring-red-200'
      : 'border-gray-300 focus:border-blue-500 focus:ring-2 focus:ring-blue-100');

  const finalPlaceholder = placeholder || `Enter ${label?.toLowerCase?.() || 'value'}`;

  /* ------------------------------------------------------
     OVERRIDE SUPPORT
  ------------------------------------------------------ */
  if (type === 'file' && overrideFileComponent) return overrideFileComponent();
  if (type === 'checkbox' && overrideCheckboxComponent) return overrideCheckboxComponent();

  /* ------------------------------------------------------
     GENERIC RENDERER
  ------------------------------------------------------ */

  switch (type) {
    case 'text':
      return (
        <div className="relative">
          <IconToUse
            size={16}
            className={`absolute left-3 top-1/2 -translate-y-1/2 ${
              hasError ? 'text-red-400' : 'text-gray-400'
            }`}
          />

          <Input
            {...field}
            disabled={disabled}
            className={`${inputClassName} pl-9`}
            placeholder={finalPlaceholder}
          />
        </div>
      );

    case 'number':
      return (
        <div className="relative">
          <IconToUse
            size={16}
            className={`absolute left-3 top-1/2 -translate-y-1/2 ${
              hasError ? 'text-red-400' : 'text-gray-400'
            }`}
          />

          <Input
            type="number"
            {...field}
            disabled={disabled}
            className={`${inputClassName} pl-9`}
          />
        </div>
      );

    case 'textarea':
      return (
        <Textarea
          {...field}
          disabled={disabled}
          className={`${inputClassName} min-h-[90px] resize-y`}
          placeholder={finalPlaceholder}
        />
      );

    case 'date':
      return (
        <div className="relative">
          <IconToUse
            size={16}
            className={`absolute left-3 top-1/2 -translate-y-1/2 ${
              hasError ? 'text-red-400' : 'text-gray-400'
            }`}
          />

          <Input type="date" {...field} disabled={disabled} className={`${inputClassName} pl-9`} />
        </div>
      );

    case 'datetime':
      return (
        <div className="relative">
          <IconToUse
            size={16}
            className={`absolute left-3 top-1/2 -translate-y-1/2 ${
              hasError ? 'text-red-400' : 'text-gray-400'
            }`}
          />

          <Input
            type="datetime-local"
            {...field}
            disabled={disabled}
            className={`${inputClassName} pl-9`}
          />
        </div>
      );

    case 'select':
      return (
        <div className="relative">
          <IconToUse
            size={16}
            className={`absolute left-3 top-1/2 -translate-y-1/2 ${
              hasError ? 'text-red-400' : 'text-gray-400'
            }`}
          />

          <select
            {...field}
            disabled={disabled}
            className={`${inputClassName} pl-9 bg-white cursor-pointer text-sm`}>
            <option value="">Select an option...</option>
            {options.map((o, i) => (
              <option key={i} value={o}>
                {o}
              </option>
            ))}
          </select>
        </div>
      );

    case 'checkbox':
      return (
        <label className="flex items-center gap-3">
          <Checkbox checked={field.value} onCheckedChange={field.onChange} disabled={disabled} />
          <span className="text-sm font-medium">{label}</span>
        </label>
      );
    case 'address_india':
      return <AddressIndiaField value={field.value} onChange={field.onChange} />;

    case 'file':
      return (
        <label
          className={`flex items-center gap-3 cursor-pointer border p-3 rounded-lg ${
            hasError ? 'border-red-300 bg-red-50' : 'bg-gray-50'
          }`}>
          <IconToUse
            size={16}
            className={`absolute left-3 top-1/2 -translate-y-1/2 ${
              hasError ? 'text-red-400' : 'text-gray-400'
            }`}
          />

          <span className={`text-sm ${hasError ? 'text-red-600' : 'text-gray-600'}`}>
            Upload File
          </span>
          <input
            type="file"
            disabled={disabled}
            className="hidden"
            onChange={(e) => field.onChange(e.target.files)}
          />
        </label>
      );

    default:
      return (
        <Input
          {...field}
          disabled={disabled}
          className={inputClassName}
          placeholder={finalPlaceholder}
        />
      );
  }
}
