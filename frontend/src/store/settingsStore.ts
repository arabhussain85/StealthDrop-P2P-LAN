import { create } from 'zustand';
import type { AppSettings } from '@/types';

const getInitialTheme = (): 'dark' | 'light' | 'system' => {
    if (typeof window !== 'undefined') {
        const saved = localStorage.getItem('stealthdrop-theme');
        if (saved === 'dark' || saved === 'light' || saved === 'system') return saved;
    }
    return 'dark';
};

interface SettingsStore {
    settings: AppSettings;
    isLoaded: boolean;
    setSettings: (settings: AppSettings) => void;
    updateSetting: <K extends keyof AppSettings>(key: K, value: AppSettings[K]) => void;
    setTheme: (theme: 'dark' | 'light' | 'system') => void;
}

export const useSettingsStore = create<SettingsStore>((set) => ({
    settings: {
        device_id: '',
        device_name: '',
        download_dir: '',
        auto_accept_trusted: false,
        encryption_enabled: false,
        max_concurrent_transfers: 5,
        chunk_size: 1048576,
        theme: getInitialTheme(),
        notifications_enabled: true,
        sound_enabled: true,
        discovery_port: 55000,
        transfer_port: 55100,
        api_port: 8000,
    },
    isLoaded: false,

    setSettings: (settings) => {
        set({ settings, isLoaded: true });
        applyTheme(settings.theme);
    },

    updateSetting: (key, value) =>
        set((state) => {
            const updated = { ...state.settings, [key]: value };
            if (key === 'theme') {
                applyTheme(value as string);
                localStorage.setItem('stealthdrop-theme', value as string);
            }
            return { settings: updated };
        }),

    setTheme: (theme) =>
        set((state) => {
            applyTheme(theme);
            localStorage.setItem('stealthdrop-theme', theme);
            return { settings: { ...state.settings, theme } };
        }),
}));

function applyTheme(theme: string) {
    if (typeof document === 'undefined') return;
    const root = document.documentElement;
    if (theme === 'system') {
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        root.setAttribute('data-theme', prefersDark ? 'dark' : 'light');
    } else {
        root.setAttribute('data-theme', theme);
    }
}

// Apply theme on load
if (typeof window !== 'undefined') {
    applyTheme(getInitialTheme());
}
