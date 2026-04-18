// src/components/notifications/NotificationBellDropdown.jsx

import { useState } from 'react';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';

import { Bell, CheckCircle2, FileText, Eye } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useNotifications, useMarkAsRead } from '@/hooks/useNotifications';
import NotificationModal from './NotificationModal';
import { GET_NOTIFICATION_URL } from '@/utils/urls';

export default function NotificationBellDropdown() {
  const [modalOpen, setModalOpen] = useState(false);

  const { data: notifications = [] } = useNotifications();
  const markReadMutation = useMarkAsRead();

  const unread = notifications.filter((n) => !n.is_read).length;

  const sorted = [...notifications].sort((a, b) => {
    if (a.is_read === b.is_read) return new Date(b.created_at) - new Date(a.created_at);

    return a.is_read ? 1 : -1;
  });

  const handleMarkRead = (id) => {
    markReadMutation.mutate(id);
  };

  return (
    <>
      <Popover>
        <PopoverTrigger asChild>
          <button className="relative p-2 rounded-lg hover:bg-accent transition">
            <Bell size={22} className="text-muted-foreground" />

            {unread > 0 && (
              <span className="absolute top-1 right-1 bg-red-600 text-white text-xs px-1.5 py-0.5 rounded-full">
                {unread}
              </span>
            )}
          </button>
        </PopoverTrigger>

        {/* ---------------- POPUP BODY ---------------- */}
        <PopoverContent className="w-80 p-0">
          <div className="border-b px-4 py-2 font-semibold">Notifications</div>

          <div className="max-h-72 overflow-y-auto divide-y">
            {sorted.slice(0, 8).map((n) => (
              <div
                key={n.id}
                className={`flex items-start gap-3 p-3 text-sm cursor-pointer hover:bg-muted/40 ${
                  !n.is_read ? 'bg-primary/5' : ''
                }`}
                onClick={() => {
                  if (!n.is_read) handleMarkRead(n.id);
                  window.location.href = GET_NOTIFICATION_URL(
                    n.concerned_model,
                    n.row_id_of_concerned_model
                  );
                }}>
                <FileText size={16} className="text-blue-600 mt-1" />

                <div className="flex-1">
                  <div>{n.description}</div>
                  <div className="text-xs text-muted-foreground mt-1">{n.created_at}</div>
                </div>

                {n.is_read && <CheckCircle2 className="text-green-500" size={16} />}
              </div>
            ))}

            {sorted.length === 0 && (
              <p className="text-center text-muted-foreground py-6">No notifications</p>
            )}
          </div>

          <Button
            variant="ghost"
            className="w-full rounded-none flex items-center gap-2 py-2"
            onClick={() => setModalOpen(true)}>
            <Eye size={16} /> View All
          </Button>
        </PopoverContent>
      </Popover>

      {/* ---------------- FULL MODAL ---------------- */}
      <NotificationModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        notifications={sorted}
        onMarkRead={handleMarkRead}
      />
    </>
  );
}
