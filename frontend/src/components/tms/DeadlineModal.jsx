import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter
} from '@/components/ui/dialog';
import { useEffect, useState } from 'react';
import { Button } from '../ui/button';
import { Label } from '../ui/label';
import { Input } from '../ui/input';

export function DeadlineModal({ open, onClose, currentDeadline, onSave }) {
  const [value, setValue] = useState(
    currentDeadline ? new Date(currentDeadline).toISOString().slice(0, 16) : ''
  );

  useEffect(() => {
    setValue(currentDeadline ? new Date(currentDeadline).toISOString().slice(0, 16) : '');
  }, [currentDeadline]);

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle className="text-lg font-semibold">Update Deadline</DialogTitle>
        </DialogHeader>

        <div className="mt-4 space-y-2">
          <Label>Select New Deadline</Label>
          <Input type="datetime-local" value={value} onChange={(e) => setValue(e.target.value)} />
        </div>

        <DialogFooter className="mt-6">
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>

          <Button
            onClick={() => onSave(value)}
            className="bg-indigo-600 hover:bg-indigo-700 text-white">
            Update Deadline
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
