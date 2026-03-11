# StealthDrop — P2P LAN File Transfer

<div align="center">

**Zero-config peer-to-peer file transfer on your local network.**  
No cloud. No accounts. No compromise.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.0-3178C6?logo=typescript&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

## Features

- **Zero-Config Discovery** — Devices auto-discover via UDP broadcast on port 55000
- **Chunk-Based Transfers** — Stream files of any size with pause, resume, and cancel
- **AES-256 Encryption** — Optional per-transfer encryption with AES-256-GCM
- **Real-Time Dashboard** — Live progress bars, speed graphs, and ETA via WebSocket
- **Transfer History** — Full SQLite-backed log with filters and CSV export
- **Drag & Drop** — Drop files directly onto device cards to send
- **Folder Support** — Auto-zips folders before transfer
- **Desktop Notifications** — System notifications on transfer events
- **Dark/Light Theme** — Persisted to localStorage with system preference support
- **PIN Protection** — Optional per-device PIN authentication
- **100% Local** — Zero internet, zero external API calls

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Frontend (React)                   │
│  Vite + TypeScript + Tailwind + Zustand + Recharts  │
│        WebSocket ◄──── Real-time Updates            │
└────────────────────────┬────────────────────────────┘
                         │ HTTP + WS
┌────────────────────────┴────────────────────────────┐
│                 Backend (FastAPI)                     │
│  ┌──────────┐  ┌───────────┐  ┌──────────────────┐  │
│  │ Discovery│  │ Transfer  │  │    Database       │  │
│  │  (UDP)   │  │  Engine   │  │   (SQLAlchemy)    │  │
│  │ Port     │  │ TCP Server│  │   SQLite          │  │
│  │ 55000    │  │ Port      │  │                   │  │
│  └──────────┘  │ 55100     │  └──────────────────┘  │
│                └───────────┘                         │
│  ┌──────────────────────────────────────────────┐   │
│  │           Security (AES-256-GCM + PIN)        │   │
│  └──────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- npm

### Backend

```bash
cd backend
pip install -r requirements.txt
python main.py
```

The API server starts on `http://localhost:8000`. Swagger docs at `/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Opens at `http://localhost:5173` with auto-proxy to the backend.

### Production Build

```bash
cd frontend
npm run build
# Serve the dist/ folder with any static server, or embed in PyInstaller
```

---

## Project Structure

```
stealthdrop/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # Pydantic Settings (.env)
│   ├── logging_config.py        # Structlog setup
│   ├── discovery/               # UDP broadcast engine
│   │   ├── broadcaster.py       # AsyncIO UDP protocol
│   │   └── models.py            # Device models
│   ├── transfer/                # File transfer engine
│   │   ├── engine.py            # Chunk streaming + SHA-256
│   │   ├── server.py            # TCP receiver
│   │   ├── client.py            # TCP sender
│   │   ├── manager.py           # Queue + concurrency control
│   │   ├── models.py            # Transfer models
│   │   └── folder_utils.py      # Auto-zip folders
│   ├── security/                # Encryption + PIN
│   │   ├── encryption.py        # AES-256-GCM
│   │   └── pin.py               # PIN auth
│   ├── database/                # SQLAlchemy + SQLite
│   │   ├── engine.py            # Async engine
│   │   ├── models.py            # ORM models
│   │   └── crud.py              # CRUD operations
│   ├── api/                     # REST + WebSocket routes
│   │   ├── devices.py           # Device management
│   │   ├── transfers.py         # Transfer control
│   │   ├── history.py           # Transfer history
│   │   ├── settings.py          # App settings
│   │   └── websocket.py         # WebSocket events
│   └── tests/                   # Pytest unit tests
│       ├── test_transfer_engine.py
│       ├── test_discovery.py
│       └── test_encryption.py
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Root component
│   │   ├── index.css            # Design system
│   │   ├── types/               # TypeScript interfaces
│   │   ├── store/               # Zustand stores
│   │   ├── hooks/               # WebSocket hook
│   │   ├── api/                 # API client
│   │   ├── lib/                 # Utilities
│   │   ├── components/          # UI components
│   │   │   ├── layout/          # TopBar, Sidebar
│   │   │   ├── modals/          # IncomingTransferModal
│   │   │   └── notifications/   # ToastProvider
│   │   └── pages/               # Dashboard, History, Settings
│   └── index.html
├── docs/
│   └── architecture.md
└── README.md
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check + server info |
| GET | `/api/status` | Server status |
| GET | `/api/devices` | List discovered devices |
| PUT | `/api/devices/{id}/nickname` | Set device nickname |
| POST | `/api/devices/{id}/block` | Block/unblock device |
| POST | `/api/devices/{id}/trust` | Trust/untrust device |
| POST | `/api/transfers/send` | Send file to device |
| POST | `/api/transfers/send-multiple` | Send multiple files |
| GET | `/api/transfers/active` | List active transfers |
| POST | `/api/transfers/{id}/pause` | Pause transfer |
| POST | `/api/transfers/{id}/resume` | Resume transfer |
| POST | `/api/transfers/{id}/cancel` | Cancel transfer |
| POST | `/api/transfers/accept` | Accept/reject incoming |
| GET | `/api/history` | List transfer history |
| GET | `/api/history/export/csv` | Export as CSV |
| DELETE | `/api/history` | Clear all history |
| GET | `/api/settings` | Get settings |
| PUT | `/api/settings` | Update settings |
| WS | `/ws` | Real-time WebSocket |

---

## Configuration

All settings configurable via `.env` or the Settings panel:

| Variable | Default | Description |
|----------|---------|-------------|
| `DEVICE_NAME` | hostname | Display name |
| `DOWNLOAD_DIR` | ~/Downloads/StealthDrop | Save location |
| `DISCOVERY_PORT` | 55000 | UDP broadcast port |
| `TRANSFER_PORT` | 55100 | TCP transfer port |
| `API_PORT` | 8000 | HTTP API port |
| `MAX_CONCURRENT_TRANSFERS` | 5 | Parallel transfers |
| `CHUNK_SIZE` | 1048576 | Chunk size (bytes) |
| `ENCRYPTION_ENABLED` | false | Default encryption |

---

## Testing

```bash
# Backend
cd backend
python -m pytest tests/ -v

# Frontend
cd frontend
npm run build  # Type checking + bundle
```

---

## Security

- **100% Local** — All traffic stays on LAN, no internet required
- **AES-256-GCM** — Per-chunk encryption with 12-byte nonces
- **SHA-256 Checksums** — Every transfer verified end-to-end
- **PIN Protection** — Optional per-device authentication
- **No Accounts** — No login, no cloud, no telemetry

---

## License

MIT
