import { create } from 'zustand';
import type { Device } from '@/types';

interface DeviceStore {
    devices: Device[];
    selectedDeviceId: string | null;
    setDevices: (devices: Device[]) => void;
    addOrUpdateDevice: (device: Device) => void;
    removeDevice: (deviceId: string) => void;
    selectDevice: (deviceId: string | null) => void;
    updateDevice: (deviceId: string, updates: Partial<Device>) => void;
}

export const useDeviceStore = create<DeviceStore>((set) => ({
    devices: [],
    selectedDeviceId: null,

    setDevices: (devices) => set({ devices }),

    addOrUpdateDevice: (device) =>
        set((state) => {
            const idx = state.devices.findIndex((d) => d.device_id === device.device_id);
            if (idx >= 0) {
                const updated = [...state.devices];
                updated[idx] = { ...updated[idx], ...device };
                return { devices: updated };
            }
            return { devices: [...state.devices, device] };
        }),

    removeDevice: (deviceId) =>
        set((state) => ({
            devices: state.devices.filter((d) => d.device_id !== deviceId),
        })),

    selectDevice: (deviceId) => set({ selectedDeviceId: deviceId }),

    updateDevice: (deviceId, updates) =>
        set((state) => ({
            devices: state.devices.map((d) =>
                d.device_id === deviceId ? { ...d, ...updates } : d
            ),
        })),
}));
