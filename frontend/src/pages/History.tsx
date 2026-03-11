import { useState, useEffect, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { historyApi } from '@/api/client';
import { formatBytes, formatSpeed, formatDate, getFileIcon } from '@/lib/utils';
import {
    ArrowUp, ArrowDown, Search, Filter, Download,
    Trash2, RefreshCw, FileText, XCircle,
} from 'lucide-react';
import type { HistoryRecord } from '@/types';

export default function History() {
    const [history, setHistory] = useState<HistoryRecord[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [search, setSearch] = useState('');
    const [statusFilter, setStatusFilter] = useState('');
    const [directionFilter, setDirectionFilter] = useState('');

    const fetchHistory = async () => {
        setLoading(true);
        setError(null);
        try {
            const res = await historyApi.list({
                status: statusFilter || undefined,
                limit: 200,
            });
            setHistory(res.history);
        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchHistory();
    }, [statusFilter]);

    const filtered = useMemo(() => {
        let result = history;
        if (search) {
            const s = search.toLowerCase();
            result = result.filter(
                (r) =>
                    r.file_name.toLowerCase().includes(s) ||
                    r.device_name.toLowerCase().includes(s)
            );
        }
        if (directionFilter) {
            result = result.filter((r) => r.direction === directionFilter);
        }
        return result;
    }, [history, search, directionFilter]);

    const handleClear = async () => {
        if (!confirm('Clear all transfer history?')) return;
        try {
            await historyApi.clear();
            setHistory([]);
        } catch { }
    };

    const handleExport = () => {
        window.open(historyApi.exportCsv(), '_blank');
    };

    return (
        <div className="flex-1 h-full overflow-y-auto p-6 space-y-4">
            <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold" style={{ color: 'var(--text-primary)' }}>
                    Transfer History
                </h2>
                <div className="flex items-center gap-2">
                    <button
                        onClick={fetchHistory}
                        className="p-2 rounded-lg transition-all hover:scale-105"
                        style={{ background: 'var(--bg-card)', color: 'var(--text-secondary)', border: '1px solid var(--border-primary)' }}
                        title="Refresh"
                    >
                        <RefreshCw size={14} />
                    </button>
                    <button
                        onClick={handleExport}
                        className="px-3 py-2 rounded-lg text-xs font-medium flex items-center gap-1.5 transition-all hover:scale-105"
                        style={{ background: 'var(--bg-card)', color: 'var(--text-secondary)', border: '1px solid var(--border-primary)' }}
                    >
                        <Download size={12} /> Export CSV
                    </button>
                    <button
                        onClick={handleClear}
                        className="px-3 py-2 rounded-lg text-xs font-medium flex items-center gap-1.5 transition-all hover:scale-105"
                        style={{ background: 'var(--danger)', color: '#fff' }}
                    >
                        <Trash2 size={12} /> Clear
                    </button>
                </div>
            </div>

            {/* Filters */}
            <div className="flex items-center gap-3">
                <div
                    className="flex items-center gap-2 px-3 py-2 rounded-lg flex-1"
                    style={{ background: 'var(--bg-input)', border: '1px solid var(--border-primary)' }}
                >
                    <Search size={14} style={{ color: 'var(--text-muted)' }} />
                    <input
                        type="text"
                        placeholder="Search by file name or device..."
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        className="bg-transparent border-none outline-none text-sm flex-1"
                        style={{ color: 'var(--text-primary)' }}
                    />
                </div>
                <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    className="px-3 py-2 rounded-lg text-xs"
                    style={{
                        background: 'var(--bg-input)',
                        color: 'var(--text-secondary)',
                        border: '1px solid var(--border-primary)',
                    }}
                >
                    <option value="">All Status</option>
                    <option value="completed">Completed</option>
                    <option value="failed">Failed</option>
                    <option value="cancelled">Cancelled</option>
                </select>
                <select
                    value={directionFilter}
                    onChange={(e) => setDirectionFilter(e.target.value)}
                    className="px-3 py-2 rounded-lg text-xs"
                    style={{
                        background: 'var(--bg-input)',
                        color: 'var(--text-secondary)',
                        border: '1px solid var(--border-primary)',
                    }}
                >
                    <option value="">All Directions</option>
                    <option value="sent">Sent</option>
                    <option value="received">Received</option>
                </select>
            </div>

            {/* Table */}
            {loading ? (
                <div className="space-y-2">
                    {[1, 2, 3, 4, 5].map((i) => (
                        <div key={i} className="rounded-xl p-4 flex items-center gap-4" style={{ background: 'var(--bg-card)' }}>
                            <div className="skeleton w-8 h-8 rounded" />
                            <div className="flex-1 space-y-1.5">
                                <div className="skeleton h-4 w-48 rounded" />
                                <div className="skeleton h-3 w-32 rounded" />
                            </div>
                            <div className="skeleton h-4 w-20 rounded" />
                            <div className="skeleton h-4 w-16 rounded" />
                        </div>
                    ))}
                </div>
            ) : error ? (
                <div className="rounded-xl p-12 text-center" style={{ background: 'var(--bg-card)' }}>
                    <XCircle size={36} style={{ color: 'var(--danger)', margin: '0 auto' }} />
                    <p className="text-sm mt-3" style={{ color: 'var(--text-secondary)' }}>{error}</p>
                    <button
                        onClick={fetchHistory}
                        className="mt-3 px-4 py-2 rounded-lg text-xs font-medium"
                        style={{ background: 'var(--accent)', color: '#fff' }}
                    >
                        Retry
                    </button>
                </div>
            ) : filtered.length === 0 ? (
                <div className="rounded-xl p-12 text-center" style={{ background: 'var(--bg-card)', border: '1px solid var(--border-primary)' }}>
                    <FileText size={36} style={{ color: 'var(--text-muted)', margin: '0 auto' }} />
                    <p className="text-sm mt-3 font-medium" style={{ color: 'var(--text-secondary)' }}>
                        No transfer history
                    </p>
                    <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                        Completed transfers will appear here
                    </p>
                </div>
            ) : (
                <div className="space-y-1.5">
                    <AnimatePresence>
                        {filtered.map((record) => (
                            <motion.div
                                key={record.transfer_id}
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                                exit={{ opacity: 0 }}
                                className="rounded-xl p-3 flex items-center gap-3 transition-colors"
                                style={{
                                    background: 'var(--bg-card)',
                                    border: '1px solid var(--border-primary)',
                                }}
                            >
                                <span className="text-lg">{getFileIcon(record.file_type)}</span>
                                <div className="flex-1 min-w-0">
                                    <p className="text-sm font-medium truncate" style={{ color: 'var(--text-primary)' }}>
                                        {record.file_name}
                                    </p>
                                    <div className="flex items-center gap-2 mt-0.5">
                                        <span className="text-xs flex items-center gap-1" style={{ color: 'var(--text-muted)' }}>
                                            {record.direction === 'sent' ? <ArrowUp size={10} /> : <ArrowDown size={10} />}
                                            {record.device_name}
                                        </span>
                                        <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                                            {formatDate(record.started_at)}
                                        </span>
                                    </div>
                                </div>
                                <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                                    {formatBytes(record.file_size)}
                                </span>
                                <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                                    {formatSpeed(record.average_speed)}
                                </span>
                                <span
                                    className="text-xs px-2 py-0.5 rounded"
                                    style={{
                                        background: record.status === 'completed'
                                            ? 'rgba(34,197,94,0.15)'
                                            : record.status === 'failed'
                                                ? 'rgba(239,68,68,0.15)'
                                                : 'rgba(107,107,127,0.15)',
                                        color: record.status === 'completed'
                                            ? 'var(--success)'
                                            : record.status === 'failed'
                                                ? 'var(--danger)'
                                                : 'var(--text-muted)',
                                    }}
                                >
                                    {record.status}
                                </span>
                                {record.encrypted && (
                                    <span className="text-xs" title="Encrypted">🔒</span>
                                )}
                            </motion.div>
                        ))}
                    </AnimatePresence>
                </div>
            )}
        </div>
    );
}
