const API_BASE = '/api';

async function request<T>(url: string, options?: RequestInit): Promise<T> {
    const res = await fetch(`${API_BASE}${url}`, {
        headers: { 'Content-Type': 'application/json', ...options?.headers },
        ...options,
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || `Request failed: ${res.status}`);
    }
    return res.json();
}

/* ─── Devices ──────────────────────────────────────────────────────────── */

export const deviceApi = {
    list: () => request<{ devices: import('@/types').Device[] }>('/devices'),
    get: (id: string) => request<import('@/types').Device>(`/devices/${id}`),
    updateNickname: (id: string, nickname: string) =>
        request(`/devices/${id}/nickname`, {
            method: 'PUT',
            body: JSON.stringify({ nickname }),
        }),
    toggleBlock: (id: string, blocked: boolean) =>
        request(`/devices/${id}/block`, {
            method: 'POST',
            body: JSON.stringify({ blocked }),
        }),
    toggleTrust: (id: string, trusted: boolean) =>
        request(`/devices/${id}/trust`, {
            method: 'POST',
            body: JSON.stringify({ trusted }),
        }),
    setPin: (id: string, pin: string) =>
        request(`/devices/${id}/pin`, {
            method: 'POST',
            body: JSON.stringify({ pin }),
        }),
    history: () => request<{ devices: any[] }>('/devices/history'),
};

/* ─── Transfers ────────────────────────────────────────────────────────── */

export const transferApi = {
    send: (filePath: string, deviceId: string, encrypted = false) =>
        request('/transfers/send', {
            method: 'POST',
            body: JSON.stringify({ file_path: filePath, device_id: deviceId, encrypted }),
        }),
    sendMultiple: (filePaths: string[], deviceId: string, encrypted = false) =>
        request('/transfers/send-multiple', {
            method: 'POST',
            body: JSON.stringify({ file_paths: filePaths, device_id: deviceId, encrypted }),
        }),
    active: () =>
        request<{ transfers: import('@/types').Transfer[] }>('/transfers/active'),
    pause: (id: string) =>
        request(`/transfers/${id}/pause`, { method: 'POST' }),
    resume: (id: string) =>
        request(`/transfers/${id}/resume`, { method: 'POST' }),
    cancel: (id: string) =>
        request(`/transfers/${id}/cancel`, { method: 'POST' }),
    accept: (transferId: string, accepted: boolean) =>
        request('/transfers/accept', {
            method: 'POST',
            body: JSON.stringify({ transfer_id: transferId, accepted }),
        }),
    reorder: (transferIds: string[]) =>
        request('/transfers/reorder', {
            method: 'POST',
            body: JSON.stringify({ transfer_ids: transferIds }),
        }),
    remove: (id: string) =>
        request(`/transfers/${id}`, { method: 'DELETE' }),
};

/* ─── History ──────────────────────────────────────────────────────────── */

export const historyApi = {
    list: (params?: {
        device_id?: string;
        status?: string;
        file_type?: string;
        date_from?: string;
        date_to?: string;
        limit?: number;
        offset?: number;
    }) => {
        const searchParams = new URLSearchParams();
        if (params) {
            Object.entries(params).forEach(([k, v]) => {
                if (v !== undefined && v !== null && v !== '') {
                    searchParams.set(k, String(v));
                }
            });
        }
        const qs = searchParams.toString();
        return request<{ history: import('@/types').HistoryRecord[] }>(
            `/history${qs ? '?' + qs : ''}`
        );
    },
    exportCsv: () => `/api/history/export/csv`,
    clear: () => request('/history', { method: 'DELETE' }),
};

/* ─── Settings ─────────────────────────────────────────────────────────── */

export const settingsApi = {
    get: () => request<import('@/types').AppSettings>('/settings'),
    update: (updates: Record<string, unknown>) =>
        request('/settings', {
            method: 'PUT',
            body: JSON.stringify(updates),
        }),
};

/* ─── Status ───────────────────────────────────────────────────────────── */

export const statusApi = {
    get: () => request<import('@/types').ServerStatus>('/status'),
};
