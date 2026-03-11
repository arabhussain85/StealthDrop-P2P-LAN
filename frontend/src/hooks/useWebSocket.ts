import { useEffect, useRef, useCallback } from 'react';
import { useDeviceStore } from '@/store/deviceStore';
import { useTransferStore } from '@/store/transferStore';
import { useNotificationStore } from '@/store/notificationStore';
import { useSettingsStore } from '@/store/settingsStore';
import type { WSEvent } from '@/types';

export function useWebSocket() {
    const wsRef = useRef<WebSocket | null>(null);
    const reconnectTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
    const { addOrUpdateDevice, removeDevice } = useDeviceStore();
    const { updateTransfer, setIncomingPrompt, addToTotalTransferred } = useTransferStore();
    const { addNotification } = useNotificationStore();
    const { settings } = useSettingsStore();

    const connect = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) return;

        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const ws = new WebSocket(`${protocol}//${window.location.host}/ws`);
        wsRef.current = ws;

        ws.onopen = () => {
            console.log('[WS] Connected');
        };

        ws.onmessage = (event) => {
            try {
                const data: WSEvent = JSON.parse(event.data);
                handleEvent(data);
            } catch (err) {
                console.error('[WS] Parse error:', err);
            }
        };

        ws.onclose = () => {
            console.log('[WS] Disconnected, reconnecting...');
            reconnectTimer.current = setTimeout(connect, 2000);
        };

        ws.onerror = (err) => {
            console.error('[WS] Error:', err);
            ws.close();
        };
    }, []);

    const handleEvent = useCallback((data: WSEvent) => {
        switch (data.event) {
            case 'device_online':
                addOrUpdateDevice(data.device);
                if (settings.notifications_enabled) {
                    addNotification({
                        type: 'info',
                        title: 'Device Connected',
                        message: `${data.device.nickname || data.device.device_name} joined the network`,
                    });
                }
                break;

            case 'device_offline':
                addOrUpdateDevice({ ...data.device, status: 'offline' });
                setTimeout(() => removeDevice(data.device.device_id), 5000);
                break;

            case 'device_updated':
                addOrUpdateDevice(data.device);
                break;

            case 'transfer_progress':
                updateTransfer(data.transfer);
                break;

            case 'transfer_complete':
                updateTransfer(data.transfer);
                if (data.transfer.status === 'completed') {
                    addToTotalTransferred(data.transfer.file_size);
                    if (settings.notifications_enabled) {
                        addNotification({
                            type: 'success',
                            title: 'Transfer Complete',
                            message: `${data.transfer.file_name} — ${data.transfer.direction === 'sent' ? 'Sent' : 'Received'}`,
                        });
                        if (settings.sound_enabled) {
                            try {
                                const audio = new Audio('/notification.mp3');
                                audio.volume = 0.3;
                                audio.play().catch(() => { });
                            } catch { }
                        }
                    }
                    if ('Notification' in window && Notification.permission === 'granted') {
                        new Notification('StealthDrop Transfer Complete', {
                            body: `${data.transfer.file_name} has been ${data.transfer.direction}`,
                            icon: '/vite.svg',
                        });
                    }
                } else if (data.transfer.status === 'failed') {
                    addNotification({
                        type: 'error',
                        title: 'Transfer Failed',
                        message: data.transfer.error_message || data.transfer.file_name,
                    });
                }
                break;

            case 'incoming_transfer':
                setIncomingPrompt(data.prompt);
                addNotification({
                    type: 'warning',
                    title: 'Incoming Transfer',
                    message: `${data.prompt.sender_device_name} wants to send ${data.prompt.file_name}`,
                    duration: 0,
                });
                break;

            case 'pong':
                break;
        }
    }, [settings.notifications_enabled, settings.sound_enabled]);

    const sendMessage = useCallback((event: Record<string, unknown>) => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify(event));
        }
    }, []);

    useEffect(() => {
        connect();
        // Request notification permission
        if ('Notification' in window && Notification.permission === 'default') {
            Notification.requestPermission();
        }
        // Ping interval
        const pingInterval = setInterval(() => {
            sendMessage({ event: 'ping', timestamp: Date.now() });
        }, 30000);

        return () => {
            clearInterval(pingInterval);
            clearTimeout(reconnectTimer.current);
            wsRef.current?.close();
        };
    }, [connect, sendMessage]);

    return { sendMessage };
}
