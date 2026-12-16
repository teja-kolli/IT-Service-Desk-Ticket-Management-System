import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, CheckCheck, Inbox } from "lucide-react";
import { fetchNotifications, markAllNotificationsRead, markNotificationRead } from "../services/admin.js";
import { timeAgo } from "../utils/format.js";
import { useToast } from "../context/ToastContext.jsx";

export default function NotificationBell() {
  const [open, setOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(false);
  const ref = useRef(null);
  const navigate = useNavigate();
  const toast = useToast();

  const load = async () => {
    try {
      setLoading(true);
      const data = await fetchNotifications();
      setNotifications(data.results || []);
      setUnread(data.unread_count || 0);
    } catch {
      /* notification failures should not disrupt the app */
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const interval = setInterval(load, 60000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const onClick = (event) => {
      if (ref.current && !ref.current.contains(event.target)) setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  const onOpen = () => {
    setOpen((current) => !current);
    if (!open) load();
  };

  const onRead = async (notification) => {
    if (!notification.is_read) {
      try {
        await markNotificationRead(notification.id);
        load();
      } catch {
        /* ignore */
      }
    }
    if (notification.ticket) {
      setOpen(false);
      navigate(`/tickets/${notification.ticket_id_display}`);
    }
  };

  const readAll = async () => {
    try {
      await markAllNotificationsRead();
      toast.success("All notifications marked as read.");
      load();
    } catch {
      toast.error("Could not update notifications.");
    }
  };

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={onOpen}
        className="relative rounded-xl border border-slate-200 bg-white p-2 text-slate-500 transition hover:bg-slate-50 hover:text-slate-700"
        aria-label="Notifications"
      >
        <Bell size={18} />
        {unread > 0 && (
          <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-bold text-white">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 top-12 z-50 w-80 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-elevated sm:w-96">
          <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
            <div>
              <p className="text-sm font-bold text-slate-800">Notifications</p>
              <p className="text-xs text-slate-500">{unread} unread</p>
            </div>
            <button
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700"
              onClick={readAll}
            >
              <CheckCheck size={14} /> Mark all read
            </button>
          </div>
          <div className="max-h-96 overflow-y-auto">
            {loading && notifications.length === 0 && (
              <p className="px-4 py-8 text-center text-sm text-slate-400">Loading…</p>
            )}
            {!loading && notifications.length === 0 && (
              <div className="flex flex-col items-center gap-2 px-4 py-10 text-slate-400">
                <Inbox size={22} />
                <p className="text-sm">No notifications yet</p>
              </div>
            )}
            {notifications.map((item) => (
              <button
                key={item.id}
                onClick={() => onRead(item)}
                className={`block w-full border-b border-slate-50 px-4 py-3 text-left transition hover:bg-slate-50 ${
                  item.is_read ? "" : "bg-brand-50/40"
                }`}
              >
                <div className="flex items-start gap-2">
                  <span
                    className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
                      item.is_read ? "bg-slate-200" : "bg-brand-500"
                    }`}
                  />
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-800">{item.title}</p>
                    {item.message && (
                      <p className="mt-0.5 line-clamp-2 text-xs text-slate-500">{item.message}</p>
                    )}
                    <p className="mt-1 text-[11px] text-slate-400">{timeAgo(item.created_at)}</p>
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
