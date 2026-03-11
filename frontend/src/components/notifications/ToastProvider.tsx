import { useNotificationStore } from '@/store/notificationStore';
import { motion, AnimatePresence } from 'framer-motion';
import { X, CheckCircle, AlertCircle, AlertTriangle, Info } from 'lucide-react';

export default function ToastProvider() {
    const { notifications, removeNotification } = useNotificationStore();

    const icons = {
        success: <CheckCircle size={16} style={{ color: 'var(--success)' }} />,
        error: <AlertCircle size={16} style={{ color: 'var(--danger)' }} />,
        warning: <AlertTriangle size={16} style={{ color: 'var(--warning)' }} />,
        info: <Info size={16} style={{ color: 'var(--info)' }} />,
    };

    const borderColors = {
        success: 'var(--success)',
        error: 'var(--danger)',
        warning: 'var(--warning)',
        info: 'var(--info)',
    };

    return (
        <div className="fixed top-20 right-4 z-[200] space-y-2 max-w-sm">
            <AnimatePresence>
                {notifications.map((notif) => (
                    <motion.div
                        key={notif.id}
                        initial={{ opacity: 0, x: 100, scale: 0.95 }}
                        animate={{ opacity: 1, x: 0, scale: 1 }}
                        exit={{ opacity: 0, x: 100, scale: 0.95 }}
                        transition={{ duration: 0.2 }}
                        className="rounded-xl p-3 flex items-start gap-3 shadow-lg"
                        style={{
                            background: 'var(--bg-card)',
                            border: '1px solid var(--border-primary)',
                            borderLeft: `3px solid ${borderColors[notif.type]}`,
                        }}
                    >
                        <span className="mt-0.5 shrink-0">{icons[notif.type]}</span>
                        <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>
                                {notif.title}
                            </p>
                            {notif.message && (
                                <p className="text-xs mt-0.5 truncate" style={{ color: 'var(--text-muted)' }}>
                                    {notif.message}
                                </p>
                            )}
                        </div>
                        <button
                            onClick={() => removeNotification(notif.id)}
                            className="shrink-0 p-0.5 rounded transition-all hover:scale-110"
                            style={{ color: 'var(--text-muted)' }}
                        >
                            <X size={12} />
                        </button>
                    </motion.div>
                ))}
            </AnimatePresence>
        </div>
    );
}
