# Lithium-Ion Battery Collection & Recycling Tracking System

**Team:** Anjali Bandare • Sneha Chakure • Krishna Machundre • Suyog Pawar (Department of Information Technology)

## Quick Start
Requires **Python 3.10+** (zero external pip dependencies).

```powershell
python backend/app.py
```
Then open **http://127.0.0.1:8000** (or double-click `run.bat`).

## Demo Accounts (Password: `demo123`)
- **Admin:** `admin@liiontrack.in`
- **Collection Staff:** `staff@liiontrack.in`
- **Citizen:** `citizen@liiontrack.in`
- **Authorized Recycler:** `recycler@liiontrack.in`

## Implemented Modules
- **Relational Database (`backend/db.py`):** SQLite schema (`users`, `collection_points`, `collection_requests`, `batches`, `batteries`, `shipments`, `recycling_records`, `audit_logs`) auto-seeded on first run.
- **REST API & Auth (`backend/app.py`, `backend/auth.py`):** Role-based token auth, Haversine nearest-point search, sequential 6-stage lifecycle enforcement (`COLLECTED → RECORDED → SORTED → TRANSPORTED → RECEIVED → RECYCLED`), audit logging, dashboard analytics, and CSV export.
- **GIS Module (`frontend/app.js`):** Interactive Leaflet.js + OpenStreetMap with toggleable layers (Collection Centres, Authorized Recyclers, Pickup Requests, Batches, Transport Routes, Service Coverage Areas), status filter, and click-to-measure nearest centre finder.
- **Role Portals:** Citizen Portal, Collection Staff Operations, Recycler View, and Admin Dashboard with charts, alerts, user/location management, CSV download, and Print/PDF export.
