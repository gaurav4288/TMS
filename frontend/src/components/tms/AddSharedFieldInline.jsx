import { useState, useMemo } from 'react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Link2, X, Check } from 'lucide-react';
import { MultiSelect } from '@/components/ui/multi-select';
import { TENDER_STAGES } from '@/utils/constants';

export default function AddSharedFieldInline({ currentStage, onCreate }) {
  const [open, setOpen] = useState(false);
  const [label, setLabel] = useState('');

  // Always include current stage
  const [selectedStages, setSelectedStages] = useState([currentStage]);

  /* -----------------------------------------
     MULTISELECT OPTIONS
  ----------------------------------------- */
  const stageOptions = useMemo(
    () =>
      TENDER_STAGES.map((s) => ({
        label: s.label,
        value: s.key,
        disabled: s.key === currentStage
      })),
    [currentStage]
  );

  const create = () => {
    if (!label.trim()) return;

    onCreate({
      label,
      shared_stages: selectedStages
    });

    // reset
    setLabel('');
    setSelectedStages([currentStage]);
    setOpen(false);
  };

  /* -----------------------------------------
     COLLAPSED BUTTON (matches AddFieldInline)
  ----------------------------------------- */
  if (!open) {
    return (
      <Button
        variant="outline"
        onClick={() => setOpen(true)}
        className="flex gap-2 items-center
          bg-gradient-to-r from-indigo-50 to-purple-50
          border-indigo-200 hover:border-indigo-300
          hover:from-indigo-100 hover:to-purple-100
          text-indigo-700 font-medium
          transition-all shadow-sm hover:shadow">
        <Link2 size={16} />
        Add Shared Field
      </Button>
    );
  }

  /* -----------------------------------------
     INLINE CREATOR CARD
  ----------------------------------------- */
  return (
    <div className="border-2 border-indigo-200 rounded-xl p-6 space-y-5 bg-white shadow-lg">
      {/* HEADER */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="h-8 w-8 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-lg flex items-center justify-center">
            <Link2 size={16} className="text-white" />
          </div>
          <h4 className="text-sm font-semibold text-gray-800">Create Shared Field</h4>
        </div>

        <button
          onClick={() => setOpen(false)}
          className="text-gray-400 hover:text-gray-600 transition-colors">
          <X size={18} />
        </button>
      </div>

      {/* FIELD LABEL */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1.5">
          Field Name <span className="text-red-500">*</span>
        </label>
        <Input
          value={label}
          onChange={(e) => setLabel(e.target.value)}
          placeholder="e.g. Technical Checklist"
          className="w-full px-4 py-2.5 rounded-lg border border-gray-300
            focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200
            transition-all"
        />
      </div>

      {/* STAGE MULTI SELECT */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1.5">Attached Stages</label>

        <div className="bg-indigo-50/40 border border-indigo-200 rounded-lg p-3">
          <MultiSelect
            options={stageOptions}
            value={selectedStages}
            defaultValue={[currentStage]}
            onValueChange={(vals) => {
              if (!vals.includes(currentStage)) {
                setSelectedStages([currentStage, ...vals]);
              } else {
                setSelectedStages(vals);
              }
            }}
            placeholder="Select stages"
            hideSelectAll
            searchable={false}
            closeOnSelect={false}
            animationConfig={{
              badgeAnimation: 'fade',
              popoverAnimation: 'scale'
            }}
          />
        </div>

        <p className="text-xs text-gray-500 mt-2">Current stage is always included</p>
      </div>

      {/* ACTIONS */}
      <div className="flex gap-3 pt-4 border-t border-gray-200">
        <Button
          size="sm"
          onClick={create}
          disabled={!label.trim()}
          className="flex-1
            bg-gradient-to-r from-indigo-600 to-purple-600
            hover:from-indigo-700 hover:to-purple-700
            text-white font-medium
            shadow-md hover:shadow-lg
            transition-all
            disabled:opacity-50 disabled:cursor-not-allowed">
          <Check size={14} className="mr-1.5" />
          Create
        </Button>

        <Button
          size="sm"
          variant="outline"
          onClick={() => setOpen(false)}
          className="flex-1 border-gray-300 hover:bg-gray-100 transition-all">
          Cancel
        </Button>
      </div>
    </div>
  );
}
