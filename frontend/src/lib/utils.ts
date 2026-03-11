import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
    return twMerge(clsx(inputs));
}

export function formatBytes(bytes: number): string {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

export function formatSpeed(bytesPerSec: number): string {
    if (bytesPerSec === 0) return '0 B/s';
    const k = 1024;
    const sizes = ['B/s', 'KB/s', 'MB/s', 'GB/s'];
    const i = Math.floor(Math.log(bytesPerSec) / Math.log(k));
    return `${parseFloat((bytesPerSec / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

export function formatETA(seconds: number): string {
    if (seconds <= 0 || !isFinite(seconds)) return '--';
    if (seconds < 60) return `${Math.ceil(seconds)}s`;
    if (seconds < 3600) {
        const m = Math.floor(seconds / 60);
        const s = Math.ceil(seconds % 60);
        return `${m}m ${s}s`;
    }
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    return `${h}h ${m}m`;
}

export function formatDate(iso: string | null): string {
    if (!iso) return '--';
    const d = new Date(iso);
    return d.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
    });
}

export function getOSIcon(os: string): string {
    const lower = os.toLowerCase();
    if (lower.includes('windows') || lower === 'win32') return '🪟';
    if (lower.includes('darwin') || lower.includes('mac')) return '🍎';
    if (lower.includes('linux')) return '🐧';
    return '💻';
}

export function getFileIcon(fileType: string): string {
    const type = fileType.toLowerCase();
    if (['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg', 'bmp'].includes(type)) return '🖼️';
    if (['mp4', 'avi', 'mkv', 'mov', 'wmv', 'flv'].includes(type)) return '🎬';
    if (['mp3', 'wav', 'flac', 'aac', 'ogg'].includes(type)) return '🎵';
    if (['pdf'].includes(type)) return '📕';
    if (['doc', 'docx', 'txt', 'rtf', 'odt'].includes(type)) return '📄';
    if (['xls', 'xlsx', 'csv'].includes(type)) return '📊';
    if (['zip', 'rar', '7z', 'tar', 'gz'].includes(type)) return '📦';
    if (['exe', 'msi', 'dmg', 'deb', 'rpm'].includes(type)) return '⚙️';
    if (['py', 'js', 'ts', 'jsx', 'tsx', 'java', 'cpp', 'c', 'rs'].includes(type)) return '💻';
    return '📎';
}
