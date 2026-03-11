/* ─── Device Types ─────────────────────────────────────────────────────── */

export type DeviceStatus = 'online' | 'offline';
export type OSType = 'Windows' | 'Darwin' | 'Linux' | string;

export interface Device {
    device_id: string;
    device_name: string;
    os_type: OSType;
    ip_address: string;
    port: number;
    status: DeviceStatus;
    is_trusted: boolean;
    is_blocked: boolean;
    nickname: string | null;
}

/* ─── Transfer Types ───────────────────────────────────────────────────── */

export type TransferStatusType =
    | 'queued'
    | 'waiting_acceptance'
    | 'connecting'
    | 'transferring'
    | 'paused'
    | 'completed'
    | 'failed'
    | 'cancelled';

export type TransferDirection = 'sent' | 'received';

export interface Transfer {
    transfer_id: string;
    file_name: string;
    file_size: number;
    file_type: string;
    file_path: string | null;
    direction: TransferDirection;
    device_id: string;
    device_name: string;
    status: TransferStatusType;
    transferred_bytes: number;
    speed: number;
    average_speed: number;
    eta_seconds: number;
    progress: number;
    checksum: string | null;
    encrypted: boolean;
    error_message: string | null;
    queue_position: number;
    started_at: string | null;
    speed_history: number[];
}

export interface IncomingTransferPrompt {
    transfer_id: string;
    file_name: string;
    file_size: number;
    file_type: string;
    sender_device_id: string;
    sender_device_name: string;
    encrypted: boolean;
}

/* ─── History Types ────────────────────────────────────────────────────── */

export interface HistoryRecord {
    transfer_id: string;
    file_name: string;
    file_size: number;
    file_type: string;
    direction: TransferDirection;
    device_id: string;
    device_name: string;
    status: string;
    transferred_bytes: number;
    average_speed: number;
    checksum: string | null;
    encrypted: boolean;
    error_message: string | null;
    file_path: string | null;
    started_at: string | null;
    completed_at: string | null;
}

/* ─── Settings Types ───────────────────────────────────────────────────── */

export interface AppSettings {
    device_id: string;
    device_name: string;
    download_dir: string;
    auto_accept_trusted: boolean;
    encryption_enabled: boolean;
    max_concurrent_transfers: number;
    chunk_size: number;
    theme: 'dark' | 'light' | 'system';
    notifications_enabled: boolean;
    sound_enabled: boolean;
    discovery_port: number;
    transfer_port: number;
    api_port: number;
}

/* ─── WebSocket Event Types ────────────────────────────────────────────── */

export interface WSDeviceEvent {
    event: 'device_online' | 'device_offline' | 'device_updated';
    device: Device;
}

export interface WSTransferProgressEvent {
    event: 'transfer_progress';
    transfer: Transfer;
}

export interface WSTransferCompleteEvent {
    event: 'transfer_complete';
    transfer: Transfer;
}

export interface WSIncomingTransferEvent {
    event: 'incoming_transfer';
    prompt: IncomingTransferPrompt;
}

export interface WSPongEvent {
    event: 'pong';
    timestamp: number;
}

export type WSEvent =
    | WSDeviceEvent
    | WSTransferProgressEvent
    | WSTransferCompleteEvent
    | WSIncomingTransferEvent
    | WSPongEvent;

/* ─── API Response Types ───────────────────────────────────────────────── */

export interface ServerStatus {
    online: boolean;
    device_name: string;
    local_ip: string;
    os: string;
    discovered_devices: number;
    active_transfers: number;
    ws_connections: number;
}

export interface ApiResponse<T = unknown> {
    success?: boolean;
    error?: string;
    data?: T;
}
