# StealthDrop Architecture

## Overview

StealthDrop is a peer-to-peer LAN file transfer application with a Python/FastAPI backend and React/TypeScript frontend. All communication happens over the local network with zero external connectivity.

## Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        Client Machine                        │
│                                                              │
│  ┌──────────────────────┐    ┌────────────────────────────┐ │
│  │   React Frontend     │    │    FastAPI Backend          │ │
│  │                      │◄──►│                            │ │
│  │  - Zustand (state)   │ WS │  - Discovery (UDP 55000)   │ │
│  │  - React Query       │    │  - Transfer Server (TCP)   │ │
│  │  - Recharts          │ HTTP│  - WebSocket Hub           │ │
│  │  - Framer Motion     │    │  - SQLAlchemy (SQLite)     │ │
│  │  - react-dropzone    │    │  - AES-256-GCM             │ │
│  └──────────────────────┘    └────────────────────────────┘ │
│                                       │                      │
└───────────────────────────────────────┼──────────────────────┘
                                        │ UDP Broadcast + TCP
┌───────────────────────────────────────┼──────────────────────┐
│                        Peer Machine   │                      │
│                                       ▼                      │
│  ┌────────────────────────────────────────────────────────┐  │
│  │    FastAPI Backend (same architecture)                  │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

## Data Flow

### Device Discovery
1. Each instance broadcasts a JSON packet via UDP every 2 seconds
2. Packets contain: device_id, device_name, os_type, transfer_port
3. Devices are tracked with a 6-second timeout (3 missed heartbeats = offline)
4. State changes propagated to frontend via WebSocket

### File Transfer Protocol
1. Sender initiates TCP connection to receiver's transfer port
2. Metadata frame sent: `META` marker + 4-byte length + JSON metadata
3. Receiver prompts user for acceptance (or auto-accepts trusted)
4. File chunks sent: `DATA` marker + 4-byte length + chunk data
5. Completion: `DONE` marker + SHA-256 checksum
6. Each chunk optionally AES-256-GCM encrypted before transmission

### State Management
- **Backend**: Singleton instances for discovery, transfer server/client/manager
- **Frontend**: Zustand stores (devices, transfers, settings, notifications)
- **Persistence**: SQLite for history + settings; localStorage for theme

### Desktop Packaging & Native APIs
- **PyWebview Desktop Wrapper**: StealDrop uses `desktop.py` to wrap the FastAPI backend and React frontend into a native OS window via PyWebview.
- **Folder Support**: By exposing `window.pywebview.api.select_folder()`, the frontend can request native absolute folder paths. The backend `folder_utils.py` then automatically zips these directories on the fly before streaming them via the TCP transfer engine.

### Security & Rate Limiting
- **Rate Limiting**: `slowapi` is integrated as a FastAPI middleware. Sensitive endpoints (like `/api/devices/{device_id}/pin`) are capped (e.g., 5 requests/minute) to prevent brute-force attacks.
- **PIN Protection Model**: 
  - *Future Mapping*: Devices can configure a local PIN. Senders must include this PIN (or its hash) in the TCP `META` payload. The transfer server validates the PIN before accepting the connection, dropping unauthorized connections instantly. 

### Network Resiliency
- **Dynamic Port Fallback**: If default ports (`API=8000`, `Transfer=55100`) are occupied, the backend iteratively probes and binds to the next available increment. The UDP discovery beacon automatically broadcasts this negotiated port to peers.
- **Firewall Handling**: By binding to `0.0.0.0`, the OS triggers the native Windows/macOS firewall permission dialog on the first launch, enabling necessary UDP/TCP traffic.

## Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 55000 | UDP | Device discovery broadcast |
| 55100+ | TCP | File transfer data (auto-fallback on conflict) |
| 8000 | HTTP/WS | REST API + WebSocket |
