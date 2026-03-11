import { create } from 'zustand';
import type { Transfer, IncomingTransferPrompt } from '@/types';

interface TransferStore {
    transfers: Transfer[];
    incomingPrompt: IncomingTransferPrompt | null;
    totalTransferred: number;

    setTransfers: (transfers: Transfer[]) => void;
    updateTransfer: (transfer: Transfer) => void;
    removeTransfer: (transferId: string) => void;
    setIncomingPrompt: (prompt: IncomingTransferPrompt | null) => void;
    addToTotalTransferred: (bytes: number) => void;
}

export const useTransferStore = create<TransferStore>((set) => ({
    transfers: [],
    incomingPrompt: null,
    totalTransferred: 0,

    setTransfers: (transfers) => set({ transfers }),

    updateTransfer: (transfer) =>
        set((state) => {
            const idx = state.transfers.findIndex(
                (t) => t.transfer_id === transfer.transfer_id
            );
            if (idx >= 0) {
                const updated = [...state.transfers];
                updated[idx] = transfer;
                return { transfers: updated };
            }
            return { transfers: [...state.transfers, transfer] };
        }),

    removeTransfer: (transferId) =>
        set((state) => ({
            transfers: state.transfers.filter((t) => t.transfer_id !== transferId),
        })),

    setIncomingPrompt: (prompt) => set({ incomingPrompt: prompt }),

    addToTotalTransferred: (bytes) =>
        set((state) => ({ totalTransferred: state.totalTransferred + bytes })),
}));
