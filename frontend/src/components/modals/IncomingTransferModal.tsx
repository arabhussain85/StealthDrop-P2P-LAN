import { motion, AnimatePresence } from 'framer-motion';
import { useTransferStore } from '@/store/transferStore';
import { transferApi } from '@/api/client';
import { formatBytes, getFileIcon } from '@/lib/utils';
import { Shield, X, Check } from 'lucide-react';

export default function IncomingTransferModal() {
    const { incomingPrompt, setIncomingPrompt } = useTransferStore();

    if (!incomingPrompt) return null;

    const handleAccept = async () => {
        try {
            await transferApi.accept(incomingPrompt.transfer_id, true);
        } catch { }
        setIncomingPrompt(null);
    };

    const handleReject = async () => {
        try {
            await transferApi.accept(incomingPrompt.transfer_id, false);
        } catch { }
        setIncomingPrompt(null);
    };

    return (
        <AnimatePresence>
            <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="fixed inset-0 z-[100] flex items-center justify-center"
                style={{ background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }}
                onClick={handleReject}
            >
                <motion.div
                    initial={{ scale: 0.9, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    exit={{ scale: 0.9, opacity: 0 }}
                    className="rounded-2xl p-6 w-[400px] max-w-[90vw]"
                    style={{
                        background: 'var(--bg-card)',
                        border: '1px solid var(--border-primary)',
                        boxShadow: '0 25px 50px rgba(0,0,0,0.5)',
                    }}
                    onClick={(e) => e.stopPropagation()}
                >
                    {/* Header */}
                    <div className="flex items-center justify-between mb-4">
                        <h3 className="text-base font-semibold" style={{ color: 'var(--text-primary)' }}>
                            Incoming Transfer
                        </h3>
                        <button
                            onClick={handleReject}
                            className="p-1 rounded-lg transition-all hover:scale-110"
                            style={{ color: 'var(--text-muted)' }}
                        >
                            <X size={16} />
                        </button>
                    </div>

                    {/* File info */}
                    <div
                        className="rounded-xl p-4 mb-4"
                        style={{ background: 'var(--bg-tertiary)' }}
                    >
                        <div className="flex items-center gap-3">
                            <span className="text-2xl">{getFileIcon(incomingPrompt.file_type)}</span>
                            <div>
                                <p className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>
                                    {incomingPrompt.file_name}
                                </p>
                                <p className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                                    {formatBytes(incomingPrompt.file_size)}
                                    {incomingPrompt.encrypted && ' · 🔒 Encrypted'}
                                </p>
                            </div>
                        </div>
                    </div>

                    {/* Sender */}
                    <div className="flex items-center gap-2 mb-5">
                        <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                            From:
                        </span>
                        <span className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>
                            {incomingPrompt.sender_device_name}
                        </span>
                    </div>

                    {/* Actions */}
                    <div className="flex gap-3">
                        <motion.button
                            whileTap={{ scale: 0.95 }}
                            onClick={handleReject}
                            className="flex-1 px-4 py-2.5 rounded-xl text-sm font-medium flex items-center justify-center gap-1.5"
                            style={{
                                background: 'var(--bg-tertiary)',
                                color: 'var(--text-secondary)',
                                border: '1px solid var(--border-primary)',
                            }}
                        >
                            <X size={14} /> Reject
                        </motion.button>
                        <motion.button
                            whileTap={{ scale: 0.95 }}
                            onClick={handleAccept}
                            className="flex-1 px-4 py-2.5 rounded-xl text-sm font-medium flex items-center justify-center gap-1.5"
                            style={{
                                background: 'linear-gradient(135deg, var(--gradient-start), var(--gradient-end))',
                                color: '#fff',
                            }}
                        >
                            <Check size={14} /> Accept
                        </motion.button>
                    </div>
                </motion.div>
            </motion.div>
        </AnimatePresence>
    );
}
