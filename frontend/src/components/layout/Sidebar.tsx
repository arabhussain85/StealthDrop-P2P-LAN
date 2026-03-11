import { useDeviceStore } from '@/store/deviceStore';
import { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { motion, AnimatePresence } from 'framer-motion';
import { Monitor, Shield, ShieldOff, MoreVertical } from 'lucide-react';
import { getOSIcon } from '@/lib/utils';
import { transferApi, deviceApi } from '@/api/client';
import { useNotificationStore } from '@/store/notificationStore';
import { useState } from 'react';
import type { Device } from '@/types';

export default function Sidebar() {
    const { devices, selectedDeviceId, selectDevice } = useDeviceStore();
    const onlineDevices = devices.filter((d) => d.status === 'online');

    return (
        <aside
            className="flex flex-col h-full border-r overflow-hidden"
            style={{
                width: 'var(--sidebar-width)',
                minWidth: 'var(--sidebar-width)',
                borderColor: 'var(--border-primary)',
                background: 'var(--bg-secondary)',
            }}
        >
            {/* Header */}
            <div className="px-4 py-3 border-b" style={{ borderColor: 'var(--border-primary)' }}>
                <h2 className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>
                    Devices on LAN
                </h2>
                <p className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                    {onlineDevices.length} device{onlineDevices.length !== 1 ? 's' : ''} online
                </p>
            </div>

            {/* Device List */}
            <div className="flex-1 overflow-y-auto p-2">
                <AnimatePresence mode="popLayout">
                    {devices.length === 0 ? (
                        <EmptyDeviceState />
                    ) : (
                        devices.map((device) => (
                            <DeviceCard
                                key={device.device_id}
                                device={device}
                                isSelected={device.device_id === selectedDeviceId}
                                onSelect={() => selectDevice(device.device_id)}
                            />
                        ))
                    )}
                </AnimatePresence>

                {/* Loading skeletons when no devices */}
                {devices.length === 0 && (
                    <div className="space-y-2 mt-2">
                        {[1, 2, 3].map((i) => (
                            <div key={i} className="rounded-xl p-3 space-y-2" style={{ background: 'var(--bg-card)' }}>
                                <div className="flex items-center gap-3">
                                    <div className="skeleton w-10 h-10 rounded-full" />
                                    <div className="flex-1 space-y-1.5">
                                        <div className="skeleton h-4 w-24 rounded" />
                                        <div className="skeleton h-3 w-32 rounded" />
                                    </div>
                                </div>
                            </div>
                        ))}
                        <p className="text-xs text-center mt-3" style={{ color: 'var(--text-muted)' }}>
                            Scanning for devices...
                        </p>
                    </div>
                )}
            </div>
        </aside>
    );
}

function EmptyDeviceState() {
    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="flex flex-col items-center justify-center py-12 px-4 text-center"
        >
            <Monitor size={40} style={{ color: 'var(--text-muted)' }} />
            <p className="text-sm mt-3 font-medium" style={{ color: 'var(--text-secondary)' }}>
                No devices found
            </p>
            <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                Ensure other StealthDrop instances are running on the same LAN
            </p>
        </motion.div>
    );
}

function DeviceCard({
    device,
    isSelected,
    onSelect,
}: {
    device: Device;
    isSelected: boolean;
    onSelect: () => void;
}) {
    const [showMenu, setShowMenu] = useState(false);
    const { addNotification } = useNotificationStore();
    const { updateDevice } = useDeviceStore();

    const onDrop = useCallback(
        async (acceptedFiles: File[]) => {
            if (device.is_blocked) {
                addNotification({ type: 'error', title: 'Device Blocked', message: 'Unblock this device to send files' });
                return;
            }
            for (const file of acceptedFiles) {
                try {
                    const filePath = (file as any).path || file.name;
                    await transferApi.send(filePath, device.device_id);
                    addNotification({
                        type: 'info',
                        title: 'Transfer Queued',
                        message: `Sending ${file.name} to ${device.nickname || device.device_name}`,
                    });
                } catch (err: any) {
                    addNotification({ type: 'error', title: 'Send Failed', message: err.message });
                }
            }
        },
        [device, addNotification]
    );

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        noClick: true,
        noKeyboard: true,
    });

    const handleToggleTrust = async () => {
        try {
            await deviceApi.toggleTrust(device.device_id, !device.is_trusted);
            updateDevice(device.device_id, { is_trusted: !device.is_trusted });
        } catch { }
        setShowMenu(false);
    };

    const handleToggleBlock = async () => {
        try {
            await deviceApi.toggleBlock(device.device_id, !device.is_blocked);
            updateDevice(device.device_id, { is_blocked: !device.is_blocked });
        } catch { }
        setShowMenu(false);
    };

    const rootProps = getRootProps();

    return (
        <motion.div
            layout
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.2 }}
        >
            <div
                {...rootProps}
                onClick={(e) => { rootProps.onClick?.(e); onSelect(); }}
                className="rounded-xl p-3 mb-1.5 cursor-pointer transition-all relative group"
                style={{
                    background: isSelected
                        ? 'var(--bg-card-hover)'
                        : isDragActive
                            ? 'var(--accent-glow)'
                            : 'var(--bg-card)',
                    border: `1px solid ${isSelected ? 'var(--border-accent)' : isDragActive ? 'var(--accent)' : 'transparent'}`,
                }}
            >
                <input {...getInputProps()} />
                <div className="flex items-center gap-3">
                    {/* Avatar */}
                    <div
                        className="w-10 h-10 rounded-full flex items-center justify-center text-lg shrink-0"
                        style={{ background: 'var(--bg-tertiary)' }}
                    >
                        {getOSIcon(device.os_type)}
                    </div>

                    {/* Info */}
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-1.5">
                            <span className="text-sm font-medium truncate" style={{ color: 'var(--text-primary)' }}>
                                {device.nickname || device.device_name}
                            </span>
                            {device.is_trusted && (
                                <Shield size={12} style={{ color: 'var(--success)' }} />
                            )}
                            {device.is_blocked && (
                                <ShieldOff size={12} style={{ color: 'var(--danger)' }} />
                            )}
                        </div>
                        <div className="flex items-center gap-2 mt-0.5">
                            <div
                                className="w-1.5 h-1.5 rounded-full"
                                style={{
                                    background: device.status === 'online' ? 'var(--success)' : 'var(--text-muted)',
                                    boxShadow: device.status === 'online' ? '0 0 6px var(--success)' : 'none',
                                }}
                            />
                            <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                                {device.ip_address} · {device.os_type}
                            </span>
                        </div>
                    </div>

                    {/* Menu */}
                    <button
                        onClick={(e) => { e.stopPropagation(); setShowMenu(!showMenu); }}
                        className="opacity-0 group-hover:opacity-100 transition-opacity p-1 rounded"
                        style={{ color: 'var(--text-muted)' }}
                    >
                        <MoreVertical size={14} />
                    </button>
                </div>

                {/* Drag overlay */}
                {isDragActive && (
                    <div className="absolute inset-0 rounded-xl flex items-center justify-center text-sm font-medium"
                        style={{ background: 'rgba(108, 99, 255, 0.15)', color: 'var(--accent)', border: '2px dashed var(--accent)', borderRadius: '0.75rem' }}>
                        Drop files to send
                    </div>
                )}

                {/* Context menu */}
                <AnimatePresence>
                    {showMenu && (
                        <motion.div
                            initial={{ opacity: 0, scale: 0.95 }}
                            animate={{ opacity: 1, scale: 1 }}
                            exit={{ opacity: 0, scale: 0.95 }}
                            className="absolute right-2 top-12 z-50 rounded-lg shadow-lg py-1 min-w-[140px]"
                            style={{ background: 'var(--bg-card)', border: '1px solid var(--border-primary)' }}
                            onClick={(e) => e.stopPropagation()}
                        >
                            <button
                                onClick={handleToggleTrust}
                                className="w-full px-3 py-1.5 text-xs text-left hover:bg-[var(--bg-card-hover)] transition-colors flex items-center gap-2"
                                style={{ color: 'var(--text-secondary)' }}
                            >
                                <Shield size={12} />
                                {device.is_trusted ? 'Untrust' : 'Trust Device'}
                            </button>
                            <button
                                onClick={handleToggleBlock}
                                className="w-full px-3 py-1.5 text-xs text-left hover:bg-[var(--bg-card-hover)] transition-colors flex items-center gap-2"
                                style={{ color: device.is_blocked ? 'var(--success)' : 'var(--danger)' }}
                            >
                                <ShieldOff size={12} />
                                {device.is_blocked ? 'Unblock' : 'Block Device'}
                            </button>
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>
        </motion.div>
    );
}
