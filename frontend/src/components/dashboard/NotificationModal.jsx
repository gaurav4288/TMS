// src/components/notifications/NotificationModal.jsx

import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { FileText, CheckCircle2 } from 'lucide-react';
import { GET_NOTIFICATION_URL } from '@/utils/urls';

export default function NotificationModal({ open, onClose, notifications, onMarkRead }) {
  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>All Notifications</DialogTitle>
        </DialogHeader>

        <div className="max-h-96 overflow-y-auto divide-y">
          {notifications.length === 0 && (
            <p className="text-center py-6 text-muted-foreground">No notifications found</p>
          )}

          {notifications.map((n) => (
            <div
              key={n.id}
              className={`flex items-start gap-3 p-3 cursor-pointer hover:bg-muted/30 ${
                n.is_read ? 'opacity-70' : 'bg-primary/5'
              }`}
              onClick={() => {
                if (!n.is_read) onMarkRead(n.id);
                window.location.href = GET_NOTIFICATION_URL(
                  n.concerned_model,
                  n.row_id_of_concerned_model
                );
              }}>
              <FileText className="text-blue-600 mt-1" size={18} />

              <div className="flex-1">
                <p className="text-sm">{n.description}</p>
                <p className="text-xs mt-1 text-muted-foreground">{n.created_at}</p>
              </div>

              {n.is_read && <CheckCircle2 className="text-green-500" size={18} />}
            </div>
          ))}
        </div>
      </DialogContent>
    </Dialog>
  );
}
