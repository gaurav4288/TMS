// src/components/AddFieldInline.jsx

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Plus, X, Check, Sparkles } from 'lucide-react';

export default function AddFieldInline({ path, onAddField, small }) {
  const [open, setOpen] = useState(false);
  const [label, setLabel] = useState('');
  const [type, setType] = useState('text');
  const [required, setRequired] = useState(false);
  const [choices, setChoices] = useState('');

  const create = () => {
    if (!label.trim()) return;

    const field = {
      label,
      type,
      required,
      origin: 'dynamic'
    };

    if (type === 'select') {
      field.choices = choices.split(',').map((c) => c.trim());
    }

    onAddField('add', path, field);

    setOpen(false);
    setLabel('');
    setType('text');
    setRequired(false);
    setChoices('');
  };

  if (!open)
    return (
      <Button
        variant="outline"
        size={small ? 'sm' : 'default'}
        onClick={() => setOpen(true)}
        className="flex gap-2 items-center bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200 hover:border-blue-300 hover:from-blue-100 hover:to-indigo-100 text-blue-700 font-medium transition-all shadow-sm hover:shadow">
        <Plus size={16} className="animate-pulse" />
        Add New Field
      </Button>
    );

  return (
    <div className=" border-2 border-blue-200 rounded-xl p-6 shadow-lg">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="h-8 w-8 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-lg flex items-center justify-center">
            <Sparkles size={16} className="text-white" />
          </div>
          <h3 className="text-lg font-semibold text-gray-800">Create New Field</h3>
        </div>
        <button
          onClick={() => setOpen(false)}
          className="text-gray-400 hover:text-gray-600 transition-colors">
          <X size={20} />
        </button>
      </div>

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1.5">
            Field Label <span className="text-red-500">*</span>
          </label>
          <Input
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            placeholder="e.g., Tender Details, Submission Deadline, etc."
            className="w-full px-4 py-2.5 rounded-lg border border-gray-300 focus:border-blue-500 focus:ring-2 focus:ring-blue-200 transition-all"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1.5">Field Type</label>
          <select
            className="w-full px-4 py-2.5 rounded-lg border border-gray-300 focus:border-blue-500 focus:ring-2 focus:ring-blue-200 transition-all bg-white"
            value={type}
            onChange={(e) => setType(e.target.value)}>
            <option value="text">📝 Text Input</option>
            <option value="textarea">📄 Text Area (Multi-line)</option>
            <option value="number">🔢 Number</option>
            <option value="checkbox">☑️ Checkbox (supports nested fields)</option>
            <option value="date">📅 Date Picker</option>
            <option value="datetime">🕐 Date & Time</option>
            <option value="select">📋 Dropdown Select</option>
            <option value="file">📎 File Upload</option>
          </select>
        </div>

        {type === 'select' && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <label className="block text-sm font-medium text-gray-700 mb-1.5">
              Dropdown Options
            </label>
            <Input
              value={choices}
              onChange={(e) => setChoices(e.target.value)}
              placeholder="Option 1, Option 2, Option 3"
              className="w-full px-4 py-2.5 rounded-lg border border-gray-300 focus:border-blue-500 focus:ring-2 focus:ring-blue-200 transition-all bg-white"
            />
            <p className="text-xs text-gray-500 mt-1.5">Separate options with commas</p>
          </div>
        )}

        <div className="flex items-center gap-3 p-4 bg-gray-50 rounded-lg border border-gray-200">
          <input
            type="checkbox"
            id="required-field"
            checked={required}
            onChange={(e) => setRequired(e.target.checked)}
            className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-2 focus:ring-blue-500"
          />
          <label
            htmlFor="required-field"
            className="text-sm font-medium text-gray-700 cursor-pointer select-none">
            Mark as required field
          </label>
        </div>
      </div>

      <div className="flex gap-3 mt-6 pt-4 border-t border-gray-200">
        <Button
          onClick={create}
          disabled={!label.trim()}
          className="flex-1 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white font-medium shadow-md hover:shadow-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed">
          <Check size={16} className="mr-2" />
          Create Field
        </Button>
        <Button
          variant="outline"
          onClick={() => setOpen(false)}
          className="flex-1 border-gray-300 hover:bg-gray-100 transition-all">
          Cancel
        </Button>
      </div>
    </div>
  );
}
