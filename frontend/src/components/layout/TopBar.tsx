import { useEffect, useState } from 'react';
import { statusApi, settingsApi, deviceApi } from '@/api/client';
import { useSettingsStore } from '@/store/settingsStore';
import { useDeviceStore } from '@/store/deviceStore';
import { Settings, Wifi, WifiOff, Moon, Sun } from 'lucide-react';
import type { ServerStatus } from '@/types';

interface TopBarProps {
    onSettingsClick: () => void;
    currentPage: string;
    onPageChange: (page: string) => void;
}

export default function TopBar({ onSettingsClick, currentPage, onPageChange }: TopBarProps) {
    const [status, setStatus] = useState<ServerStatus | null>(null);
    const { settings, setTheme } = useSettingsStore();
    const { devices } = useDeviceStore();

    useEffect(() => {
        const fetchStatus = async () => {
            try {
                const s = await statusApi.get();
                setStatus(s);
            } catch { }
        };
        fetchStatus();
        const interval = setInterval(fetchStatus, 5000);
        return () => clearInterval(interval);
    }, []);

    useEffect(() => {
        const fetchSettings = async () => {
            try {
                const s = await settingsApi.get();
                useSettingsStore.getState().setSettings(s);
            } catch { }
        };
        fetchSettings();
    }, []);

    useEffect(() => {
        const fetchDevices = async () => {
            try {
                const res = await deviceApi.list();
                useDeviceStore.getState().setDevices(res.devices);
            } catch { }
        };
        fetchDevices();
        const interval = setInterval(fetchDevices, 3000);
        return () => clearInterval(interval);
    }, []);

    const isOnline = !!status?.online;
    const isDark = settings.theme === 'dark' || (settings.theme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches);

    return (
        <header
            className="glass flex items-center justify-between px-6 h-16 border-b z-50"
            style={{
                borderColor: 'var(--border-primary)',
                background: 'var(--bg-secondary)',
            }}
        >
            {/* Left: Logo + Nav */}
            <div className="flex items-center gap-6">
                <div className="flex items-center gap-2">
                    <div
                        className="w-8 h-8 rounded-lg flex items-center justify-center text-white font-bold text-sm"
                        style={{
                            background: 'linear-gradient(135deg, var(--gradient-start), var(--gradient-end))',
                        }}
                    >
                        S
                    </div>
                    <h1 className="text-lg font-bold gradient-text">StealthDrop</h1>
                </div>

                <nav className="flex gap-1 ml-4">
                    {(['dashboard', 'history', 'settings'] as const).map((page) => (
                        <button
                            key={page}
                            onClick={() => onPageChange(page)}
                            className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-all ${currentPage !== page ? 'hover:bg-white/5' : ''}`}
                            style={{
                                background: currentPage === page ? 'var(--accent)' : 'transparent',
                                color: currentPage === page ? '#fff' : 'var(--text-secondary)',
                            }}
                        >
                            {page.charAt(0).toUpperCase() + page.slice(1)}
                        </button>
                    ))}
                </nav>
            </div>

            {/* Right: Status info */}
            <div className="flex items-center gap-4">
                <div className="flex items-center gap-3 text-sm" style={{ color: 'var(--text-secondary)' }}>
                    <div className="flex items-center gap-1.5">
                        {isOnline ? (
                            <Wifi size={14} style={{ color: 'var(--success)' }} />
                        ) : (
                            <WifiOff size={14} style={{ color: 'var(--danger)' }} />
                        )}
                        <span>{status?.local_ip || '...'}</span>
                    </div>
                    <span style={{ color: 'var(--border-primary)' }}>|</span>
                    <span>{devices.filter(d => d.status === 'online').length} devices</span>
                    <span style={{ color: 'var(--border-primary)' }}>|</span>
                    <span>{settings.device_name || '...'}</span>
                </div>

                <button
                    onClick={() => setTheme(isDark ? 'light' : 'dark')}
                    className="w-8 h-8 rounded-lg flex items-center justify-center transition-all hover:scale-110"
                    style={{ background: 'var(--bg-tertiary)', color: 'var(--text-secondary)' }}
                    title={isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
                >
                    {isDark ? <Sun size={16} /> : <Moon size={16} />}
                </button>

                <button
                    onClick={onSettingsClick}
                    className="w-8 h-8 rounded-lg flex items-center justify-center transition-all hover:scale-110"
                    style={{ background: 'var(--bg-tertiary)', color: 'var(--text-secondary)' }}
                    title="Settings"
                >
                    <Settings size={16} />
                </button>
            </div>
        </header>
    );
}
