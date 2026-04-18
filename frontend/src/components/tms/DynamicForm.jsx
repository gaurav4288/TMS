// src/components/tms/DynamicForm.jsx
import AddFieldInline from '@/components/tms/AddFieldInline';

import AddSharedFieldInline from './AddSharedFieldInline';
import SharedFieldCard from './SharedFieldCard';
import FieldBlock from './FieldBlock';

export default function DynamicForm({
  stageMeta,
  disabled,
  onCreateSharedField,
  isSupervisor,
  onAutoSave,
  onAddField,
  documentId,
  appName
}) {
  return (
    <div className="space-y-6">
      <style>{`
        @keyframes slideIn {
          from { opacity: 0; transform: translateY(-8px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes shake {
          0%, 100% { transform: translateX(0); }
          25% { transform: translateX(-4px); }
          75% { transform: translateX(4px); }
        }
        @keyframes fadeIn {
          from { opacity: 0; transform: translateY(-4px); }
          to { opacity: 1; transform: translateY(0); }
        }
        .error-shake {
          animation: shake 0.3s ease-in-out;
        }
        .animate-fadeIn {
          animation: fadeIn 0.2s ease-out;
        }
      `}</style>

      {stageMeta.fields.map((field, index) => {
        if (field.type === 'shared_field')
          return (
            <SharedFieldCard
              key={field.shared_id}
              field={field}
              tenderId={documentId}
              stageKey={stageMeta.key}
              disabled={disabled}
              deleteable={isSupervisor}
            />
          );
        return (
          <FieldBlock
            key={index}
            field={field}
            index={index}
            parentIndexPath=""
            stageKey={stageMeta.key}
            disabled={disabled}
            isSupervisor={isSupervisor}
            onAutoSave={onAutoSave}
            onAddField={onAddField}
            documentId={documentId}
            appName={appName}
            indent={0}
          />
        );
      })}

      {isSupervisor && !disabled && (
        <div className="pt-6 mt-10 border-t border-dashed border-slate-300 space-y-4">
          <AddFieldInline path="fields" onAddField={onAddField} />
          <AddSharedFieldInline currentStage={stageMeta.key} onCreate={onCreateSharedField} />
        </div>
      )}
    </div>
  );
}
