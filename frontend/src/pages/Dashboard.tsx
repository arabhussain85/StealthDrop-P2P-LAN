import { useTransferStore } from '@/store/transferStore';
import { useCallback, useMemo } from 'react';
import { useDropzone } from 'react-dropzone';
import { motion, AnimatePresence } from 'framer-motion';
import {
    Pause, Play, X, ArrowUp, ArrowDown,
    Upload, Zap, HardDrive, Activity,
} from 'lucide-react';
import { transferApi } from '@/api/client';
import { formatBytes, formatSpeed, formatETA, getFileIcon } from '@/lib/utils';
import { useDeviceStore } from '@/store/deviceStore';
import { useNotificationStore } from '@/store/notificationStore';
import { LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip } from 'recharts';

export default function Dashboard() {
    const { transfers, totalTransferred } = useTransferStore();
    const { devices } = useDeviceStore();
    const { addNotification } = useNotificationStore();

    const activeTransfers = transfers.filter((t) =>
        ['transferring', 'connecting', 'waiting_acceptance', 'queued', 'paused'].includes(t.status)
    );

    const totalSpeed = useMemo(
        () => activeTransfers.reduce((acc, t) => acc + t.speed, 0),
        [activeTransfers]
    );

    const onDrop = useCallback(async (acceptedFiles: File[]) => {
        const onlineDevices = devices.filter((d) => d.status === 'online' && !d.is_blocked);
        if (onlineDevices.length === 0) {
            addNotification({ type: 'warning', title: 'No Devices', message: 'No online devices to send to' });
            return;
        }
        const target = onlineDevices[0];
        for (const file of acceptedFiles) {
            try {
                await transferApi.send((file as any).path || file.name, target.device_id);
                addNotification({ type: 'info', title: 'Transfer Queued', message: `Sending ${file.name}` });
            } catch (err: any) {
                addNotification({ type: 'error', title: 'Error', message: err.message });
            }
        }
    }, [devices, addNotification]);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop, noClick: false });

    return (
        <div className="flex-1 h-full overflow-y-auto p-6 space-y-6">
            {/* Stats Row */}
            <div className="grid grid-cols-4 gap-4">
                <StatCard
                    icon={<Activity size={18} />}
                    label="Active Transfers"
                    value={String(activeTransfers.length)}
                    color="var(--accent)"
                />
                <StatCard
                    icon={<Zap size={18} />}
                    label="Total Speed"
                    value={formatSpeed(totalSpeed)}
                    color="var(--success)"
                />
                <StatCard
                    icon={<HardDrive size={18} />}
                    label="Total Transferred"
                    value={formatBytes(totalTransferred)}
                    color="var(--info)"
                />
                <StatCard
                    icon={<Upload size={18} />}
                    label="Online Devices"
                    value={String(devices.filter((d) => d.status === 'online').length)}
                    color="var(--warning)"
                />
            </div>

            {/* Active Transfers */}
            <div>
                <h2 className="text-sm font-semibold mb-3" style={{ color: 'var(--text-primary)' }}>
                    Active Transfers
                </h2>
                <AnimatePresence mode="popLayout">
                    {activeTransfers.length === 0 ? (
                        <div
                            {...getRootProps()}
                            className="rounded-xl border-2 border-dashed p-12 text-center cursor-pointer transition-all"
                            style={{
                                borderColor: isDragActive ? 'var(--accent)' : 'var(--border-primary)',
                                background: isDragActive ? 'var(--accent-glow)' : 'var(--bg-card)',
                            }}
                        >
                            <input {...getInputProps()} />
                            <Upload size={36} style={{ color: 'var(--text-muted)', margin: '0 auto' }} />
                            <p className="text-sm mt-3 font-medium" style={{ color: 'var(--text-secondary)' }}>
                                {isDragActive ? 'Drop files here to send' : 'No active transfers'}
                            </p>
                            <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                                Drag files onto a device in the sidebar, or drop them here
                            </p>
                        </div>
                    ) : (
                        <div className="space-y-3">
                            {activeTransfers.map((transfer) => (
                                <TransferItem key={transfer.transfer_id} transfer={transfer} />
                            ))}
                        </div>
                    )}
                </AnimatePresence>
            </div>

            {/* Completed Transfers */}
            {transfers.filter((t) => ['completed', 'failed', 'cancelled'].includes(t.status)).length > 0 && (
                <div>
                    <h2 className="text-sm font-semibold mb-3" style={{ color: 'var(--text-primary)' }}>
                        Recent
                    </h2>
                    <div className="space-y-2">
                        {transfers
                            .filter((t) => ['completed', 'failed', 'cancelled'].includes(t.status))
                            .slice(0, 5)
                            .map((transfer) => (
                                <TransferItem key={transfer.transfer_id} transfer={transfer} />
                            ))}
                    </div>
                </div>
            )}
        </div>
    );
}

function StatCard({ icon, label, value, color }: {
    icon: React.ReactNode;
    label: string;
    value: string;
    color: string;
}) {
    return (
        <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            whileHover={{ y: -4, boxShadow: '0 8px 24px var(--accent-glow)' }}
            className="rounded-xl p-4 transition-all"
            style={{ background: 'var(--bg-card)', border: '1px solid var(--border-primary)' }}
        >
            <div className="flex items-center gap-2 mb-2">
                <div className="p-1.5 rounded-lg" style={{ background: `${color}20`, color }}>
                    {icon}
                </div>
            </div>
            <p className="text-2xl font-bold" style={{ color: 'var(--text-primary)' }}>
                {value}
            </p>
            <p className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                {label}
            </p>
        </motion.div>
    );
}

function TransferItem({ transfer }: { transfer: import('@/types').Transfer }) {
    const isActive = ['transferring', 'connecting', 'waiting_acceptance', 'queued', 'paused'].includes(transfer.status);

    const handlePause = async () => {
        try {
            if (transfer.status === 'paused') {
                await transferApi.resume(transfer.transfer_id);
            } else {
                await transferApi.pause(transfer.transfer_id);
            }
        } catch { }
    };

    const handleCancel = async () => {
        try {
            await transferApi.cancel(transfer.transfer_id);
        } catch { }
    };

    const statusColor = {
        queued: 'var(--text-muted)',
        waiting_acceptance: 'var(--warning)',
        connecting: 'var(--info)',
        transferring: 'var(--accent)',
        paused: 'var(--warning)',
        completed: 'var(--success)',
        failed: 'var(--danger)',
        cancelled: 'var(--text-muted)',
    }[transfer.status] || 'var(--text-muted)';

    // Speed chart data
    const chartData = useMemo(() =>
        (transfer.speed_history || []).map((speed, i) => ({
            time: i,
            speed: speed / 1048576, // Convert to MB/s
        })),
        [transfer.speed_history]
    );

    return (
        <motion.div
            layout
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="rounded-xl p-4"
            style={{ background: 'var(--bg-card)', border: '1px solid var(--border-primary)' }}
        >
            <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-3">
                    <span className="text-xl">{getFileIcon(transfer.file_type)}</span>
                    <div>
                        <p className="text-sm font-medium truncate max-w-[300px]" style={{ color: 'var(--text-primary)' }}>
                            {transfer.file_name}
                        </p>
                        <div className="flex items-center gap-2 mt-0.5">
                            <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                                {formatBytes(transfer.file_size)}
                            </span>
                            <span className="text-xs flex items-center gap-1" style={{ color: 'var(--text-muted)' }}>
                                {transfer.direction === 'sent' ? <ArrowUp size={10} /> : <ArrowDown size={10} />}
                                {transfer.device_name}
                            </span>
                            <span
                                className="text-xs px-1.5 py-0.5 rounded"
                                style={{ background: `${statusColor}20`, color: statusColor }}
                            >
                                {transfer.status}
                            </span>
                        </div>
                    </div>
                </div>

                {isActive && (
                    <div className="flex items-center gap-1">
                        {transfer.status === 'transferring' || transfer.status === 'paused' ? (
                            <button
                                onClick={handlePause}
                                className="p-1.5 rounded-lg transition-all hover:scale-110"
                                style={{ background: 'var(--bg-tertiary)', color: 'var(--text-secondary)' }}
                                title={transfer.status === 'paused' ? 'Resume' : 'Pause'}
                            >
                                {transfer.status === 'paused' ? <Play size={14} /> : <Pause size={14} />}
                            </button>
                        ) : null}
                        <button
                            onClick={handleCancel}
                            className="p-1.5 rounded-lg transition-all hover:scale-110"
                            style={{ background: 'var(--bg-tertiary)', color: 'var(--danger)' }}
                            title="Cancel"
                        >
                            <X size={14} />
                        </button>
                    </div>
                )}
            </div>

            {/* Progress bar */}
            {isActive && (
                <div className="mb-3">
                    <div className="flex justify-between text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
                        <span>{transfer.progress.toFixed(1)}%</span>
                        <span>
                            {formatSpeed(transfer.speed)} · ETA {formatETA(transfer.eta_seconds)}
                        </span>
                    </div>
                    <div className="w-full h-2 rounded-full overflow-hidden" style={{ background: 'var(--bg-tertiary)' }}>
                        <motion.div
                            className="h-full rounded-full"
                            style={{
                                background: `linear-gradient(90deg, var(--gradient-start), var(--gradient-end))`,
                                width: `${Math.min(transfer.progress, 100)}%`,
                            }}
                            initial={false}
                            animate={{ width: `${Math.min(transfer.progress, 100)}%` }}
                            transition={{ duration: 0.3 }}
                        />
                    </div>
                </div>
            )}

            {/* Speed chart */}
            {transfer.status === 'transferring' && chartData.length > 2 && (
                <div className="h-16 mt-2">
                    <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={chartData}>
                            <XAxis dataKey="time" hide />
                            <YAxis hide />
                            <Tooltip
                                contentStyle={{
                                    background: 'var(--bg-card)',
                                    border: '1px solid var(--border-primary)',
                                    borderRadius: '8px',
                                    fontSize: '11px',
                                    color: 'var(--text-primary)',
                                }}
                                formatter={(value: any) => [`${Number(value).toFixed(1)} MB/s`, 'Speed']}
                                labelFormatter={() => ''}
                            />
                            <Line
                                type="monotone"
                                dataKey="speed"
                                stroke="var(--speed-chart)"
                                strokeWidth={2}
                                dot={false}
                                isAnimationActive={false}
                            />
                        </LineChart>
                    </ResponsiveContainer>
                </div>
            )}
        </motion.div>
    );
}
