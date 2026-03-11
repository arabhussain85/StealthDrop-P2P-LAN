import { useState } from 'react';
import { useSettingsStore } from '@/store/settingsStore';
import { settingsApi } from '@/api/client';
import { useNotificationStore } from '@/store/notificationStore';
import { motion } from 'framer-motion';
import {
    User, FolderDown, Shield, Lock, Sliders,
    Monitor, Bell, Volume2, Sun, Moon, Laptop,
    Save,
} from 'lucide-react';

export default function SettingsPage() {
    const { settings, updateSetting, setTheme } = useSettingsStore();
    const { addNotification } = useNotificationStore();
    const [deviceName, setDeviceName] = useState(settings.device_name);
    const [downloadDir, setDownloadDir] = useState(settings.download_dir);
    const [maxTransfers, setMaxTransfers] = useState(settings.max_concurrent_transfers);
    const [chunkSize, setChunkSize] = useState(settings.chunk_size);
    const [saving, setSaving] = useState(false);

    const handleSave = async () => {
        setSaving(true);
        try {
            await settingsApi.update({
                device_name: deviceName,
                download_dir: downloadDir,
                auto_accept_trusted: settings.auto_accept_trusted,
                encryption_enabled: settings.encryption_enabled,
                max_concurrent_transfers: maxTransfers,
                chunk_size: chunkSize,
                theme: settings.theme,
                notifications_enabled: settings.notifications_enabled,
                sound_enabled: settings.sound_enabled,
            });
            updateSetting('device_name', deviceName);
            updateSetting('download_dir', downloadDir);
            updateSetting('max_concurrent_transfers', maxTransfers);
            updateSetting('chunk_size', chunkSize);
            addNotification({ type: 'success', title: 'Settings Saved' });
        } catch (err: any) {
            addNotification({ type: 'error', title: 'Save Failed', message: err.message });
        } finally {
            setSaving(false);
        }
    };

    return (
        <div className="flex-1 h-full overflow-y-auto p-6">
            <div className="max-w-2xl mx-auto space-y-6">
                <h2 className="text-lg font-semibold" style={{ color: 'var(--text-primary)' }}>
                    Settings
                </h2>

                {/* Identity */}
                <Section icon={<User size={16} />} title="Identity">
                    <Field label="Device Name">
                        <input
                            type="text"
                            value={deviceName}
                            onChange={(e) => setDeviceName(e.target.value)}
                            className="w-full px-3 py-2 rounded-lg text-sm bg-transparent outline-none"
                            style={{
                                background: 'var(--bg-input)',
                                border: '1px solid var(--border-primary)',
                                color: 'var(--text-primary)',
                            }}
                        />
                    </Field>
                    <Field label="Device ID">
                        <p className="text-xs font-mono" style={{ color: 'var(--text-muted)' }}>
                            {settings.device_id}
                        </p>
                    </Field>
                </Section>

                {/* Storage */}
                <Section icon={<FolderDown size={16} />} title="Storage">
                    <Field label="Download Folder">
                        <input
                            type="text"
                            value={downloadDir}
                            onChange={(e) => setDownloadDir(e.target.value)}
                            className="w-full px-3 py-2 rounded-lg text-sm bg-transparent outline-none"
                            style={{
                                background: 'var(--bg-input)',
                                border: '1px solid var(--border-primary)',
                                color: 'var(--text-primary)',
                            }}
                        />
                    </Field>
                </Section>

                {/* Security */}
                <Section icon={<Lock size={16} />} title="Security">
                    <Toggle
                        label="Auto-accept from trusted devices"
                        description="Automatically accept transfers from trusted devices"
                        checked={settings.auto_accept_trusted}
                        onChange={(v) => updateSetting('auto_accept_trusted', v)}
                    />
                    <Toggle
                        label="Encryption enabled"
                        description="AES-256 encrypt all file transfers"
                        checked={settings.encryption_enabled}
                        onChange={(v) => updateSetting('encryption_enabled', v)}
                    />
                </Section>

                {/* Performance */}
                <Section icon={<Sliders size={16} />} title="Performance">
                    <Field label={`Max Concurrent Transfers: ${maxTransfers}`}>
                        <input
                            type="range"
                            min={1}
                            max={20}
                            value={maxTransfers}
                            onChange={(e) => setMaxTransfers(Number(e.target.value))}
                            className="w-full accent-[var(--accent)]"
                        />
                    </Field>
                    <Field label="Buffer Size">
                        <select
                            value={chunkSize}
                            onChange={(e) => setChunkSize(Number(e.target.value))}
                            className="w-full px-3 py-2 rounded-lg text-sm"
                            style={{
                                background: 'var(--bg-input)',
                                border: '1px solid var(--border-primary)',
                                color: 'var(--text-primary)',
                            }}
                        >
                            <option value={262144}>256 KB</option>
                            <option value={524288}>512 KB</option>
                            <option value={1048576}>1 MB (Default)</option>
                            <option value={2097152}>2 MB</option>
                            <option value={4194304}>4 MB</option>
                            <option value={8388608}>8 MB</option>
                        </select>
                    </Field>
                </Section>

                {/* Appearance */}
                <Section icon={<Monitor size={16} />} title="Appearance">
                    <Field label="Theme">
                        <div className="flex gap-2">
                            {([
                                { value: 'dark', icon: <Moon size={14} />, label: 'Dark' },
                                { value: 'light', icon: <Sun size={14} />, label: 'Light' },
                                { value: 'system', icon: <Laptop size={14} />, label: 'System' },
                            ] as const).map((t) => (
                                <button
                                    key={t.value}
                                    onClick={() => setTheme(t.value)}
                                    className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium transition-all"
                                    style={{
                                        background: settings.theme === t.value ? 'var(--accent)' : 'var(--bg-input)',
                                        color: settings.theme === t.value ? '#fff' : 'var(--text-secondary)',
                                        border: `1px solid ${settings.theme === t.value ? 'var(--accent)' : 'var(--border-primary)'}`,
                                    }}
                                >
                                    {t.icon} {t.label}
                                </button>
                            ))}
                        </div>
                    </Field>
                </Section>

                {/* Notifications */}
                <Section icon={<Bell size={16} />} title="Notifications">
                    <Toggle
                        label="Desktop notifications"
                        description="Show system notifications on transfer events"
                        checked={settings.notifications_enabled}
                        onChange={(v) => updateSetting('notifications_enabled', v)}
                    />
                    <Toggle
                        label="Sound alerts"
                        description="Play sound on transfer completion"
                        checked={settings.sound_enabled}
                        onChange={(v) => updateSetting('sound_enabled', v)}
                    />
                </Section>

                {/* Network Info */}
                <Section icon={<Shield size={16} />} title="Network Info">
                    <div className="grid grid-cols-3 gap-4">
                        <InfoField label="Discovery Port" value={String(settings.discovery_port)} />
                        <InfoField label="Transfer Port" value={String(settings.transfer_port)} />
                        <InfoField label="API Port" value={String(settings.api_port)} />
                    </div>
                </Section>

                {/* Save */}
                <div className="flex justify-end pt-2 pb-8">
                    <motion.button
                        whileTap={{ scale: 0.95 }}
                        onClick={handleSave}
                        disabled={saving}
                        className="px-6 py-2.5 rounded-xl text-sm font-medium flex items-center gap-2 transition-all"
                        style={{
                            background: 'linear-gradient(135deg, var(--gradient-start), var(--gradient-end))',
                            color: '#fff',
                            opacity: saving ? 0.7 : 1,
                        }}
                    >
                        <Save size={14} />
                        {saving ? 'Saving...' : 'Save Settings'}
                    </motion.button>
                </div>
            </div>
        </div>
    );
}

function Section({ icon, title, children }: { icon: React.ReactNode; title: string; children: React.ReactNode }) {
    return (
        <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="rounded-xl p-5 space-y-4"
            style={{ background: 'var(--bg-card)', border: '1px solid var(--border-primary)' }}
        >
            <div className="flex items-center gap-2 mb-1">
                <span style={{ color: 'var(--accent)' }}>{icon}</span>
                <h3 className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>
                    {title}
                </h3>
            </div>
            {children}
        </motion.div>
    );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
    return (
        <div>
            <label className="text-xs font-medium block mb-1.5" style={{ color: 'var(--text-secondary)' }}>
                {label}
            </label>
            {children}
        </div>
    );
}

function Toggle({
    label,
    description,
    checked,
    onChange,
}: {
    label: string;
    description?: string;
    checked: boolean;
    onChange: (value: boolean) => void;
}) {
    return (
        <div className="flex items-center justify-between py-1">
            <div>
                <p className="text-sm" style={{ color: 'var(--text-primary)' }}>{label}</p>
                {description && (
                    <p className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>{description}</p>
                )}
            </div>
            <button
                onClick={() => onChange(!checked)}
                className="w-10 h-5 rounded-full transition-all relative"
                style={{
                    background: checked ? 'var(--accent)' : 'var(--bg-tertiary)',
                    border: `1px solid ${checked ? 'var(--accent)' : 'var(--border-primary)'}`,
                }}
            >
                <motion.div
                    className="w-4 h-4 rounded-full absolute top-0"
                    style={{ background: '#fff' }}
                    animate={{ left: checked ? '20px' : '1px' }}
                    transition={{ duration: 0.15 }}
                />
            </button>
        </div>
    );
}

function InfoField({ label, value }: { label: string; value: string }) {
    return (
        <div className="text-center p-2 rounded-lg" style={{ background: 'var(--bg-tertiary)' }}>
            <p className="text-xs" style={{ color: 'var(--text-muted)' }}>{label}</p>
            <p className="text-sm font-mono font-medium mt-0.5" style={{ color: 'var(--text-primary)' }}>
                {value}
            </p>
        </div>
    );
}
