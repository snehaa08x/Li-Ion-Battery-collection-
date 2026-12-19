# 🔋 Li-Ion-Battery-Collection & Tracking

**Lithium-Ion Battery Collection & Recycling Tracking System**

Li-Ion Track is a web application that helps citizens request battery pickups and lets collection staff and recyclers follow each batch from collection to material recovery. A batch code connects the collection record, shipment, recycling outcome, and audit history.

Developed as a team project in the Department of Information Technology at MIT Academy of Engineering, Alandi, Pune.

[Quick start](#quick-start) · [Demo accounts](#demo-accounts) · [Workflow](#battery-tracking-workflow) · [Team contributions](#team-contributions)

## Quick start

You need **Python 3.10 or later** and a web browser. The backend runs on the Python standard library, so you don't need to install any packages with pip. The interactive map needs internet access to load external map resources.

1. Download and extract the project ZIP, or clone the repository.
2. Open a terminal in the folder containing `backend` and `frontend`.
3. Start the server.

   ```sh
   python backend/app.py
   ```

4. Open [http://127.0.0.1:8000](http://127.0.0.1:8000) and sign in with a demo account.

On Windows, you can also double-click `run.bat`. Keep the terminal open while using the app. Press `Ctrl+C` to stop the server.

The first run creates `backend/battery_tracking.db` and loads sample records. You do not need to download a database file.

## Demo accounts

All four local demo accounts use the password `demo123`.

| Role | Email | What to try |
| --- | --- | --- |
| Citizen | `citizen@liiontrack.in` | Find a nearby collection centre and submit a pickup request. |
| Collection staff | `staff@liiontrack.in` | Review requests, record a batch, and update its sorting and shipment status. |
| Authorised recycler | `recycler@liiontrack.in` | Confirm receipt of a shipment and record recovered material. |
| Administrator | `admin@liiontrack.in` | Review dashboard totals, manage users and locations, and export reports. |

> **Local demo only.** Use fictional data. The demo credentials are public. Before hosting the application, remove the shared logins, configure a private `LIION_SECRET_KEY`, and review access controls. Keep the local database and private credentials out of version control.

## Battery tracking workflow

A citizen submits a pickup request. After collection, staff track the batteries as a batch. The backend checks the user's role and enforces the following stage order.

| Stage | What happens |
| --- | --- |
| 1. Collected | Staff collect the batteries and group them into a batch. |
| 2. Recorded | Staff record details such as battery type, quantity, and weight. |
| 3. Sorted | Staff classify the batteries by type and condition. |
| 4. Transported | Staff dispatch the batch to an authorised recycler and record the shipment. |
| 5. Received | The recycler confirms that the shipment has arrived. |
| 6. Recycled | The recycler records the recycling outcome and the weight of recovered material. |

**Try tracing a batch.** Sign in as the administrator, copy a batch code from the sample records, and enter it in the batch search. Compare the current stage with the recorded history to see where the batch has been.

## Maps, monitoring, and reports

- **GIS map** — Toggle layers for collection centres, recyclers, pickup requests, batches, transport routes, and service coverage areas. Select a map location to find the nearest centre.
- **Distance calculation** — The Haversine formula estimates the distance between two geographic coordinates along the Earth's surface. The nearest centre by this measure may differ from the shortest driving route.
- **Live monitoring** — Review hub readings and alerts alongside batch and shipment activity.
- **Reporting** — Compare collected weight with recovered material, inspect audit logs, download CSV reports, or use the browser's print dialog to save a PDF.

## How the application works

The browser sends requests to the Python REST API. The backend checks authentication and permissions, applies workflow rules, and reads or writes SQLite records. The dashboard and map display the results.

| Layer | Technology | Main files |
| --- | --- | --- |
| User interface | HTML, CSS, JavaScript | `frontend/index.html`, `frontend/styles.css`, `frontend/app.js` |
| Mapping | Leaflet.js, OpenStreetMap | `frontend/app.js` |
| Web server and REST API | Python | `backend/app.py` |
| Token authentication | Python | `backend/auth.py` |
| Database and sample records | SQLite | `backend/db.py` |
| Windows launcher | Windows batch script | `run.bat` |

## Team contributions

> **Draft for team review.** The assignments below are suggestions. Confirm each member's actual work before publishing this section.

| Team member | Proposed area | Tasks to confirm |
| --- | --- | --- |
| Anjali Bandare | Dashboard and administration | Dashboard charts, user and location management, and report exports. |
| Sneha Chakure | GIS and citizen portal | Interactive map layers, nearest-centre search using the Haversine formula, and the pickup request form. |
| Krishna Machundre | Backend and database | SQLite schema, REST endpoints, authentication, and checks on batch status changes. |
| Suyog Pawar | Collection and recycling workflow | Shipment tracking, recycler forms, and testing the six-stage workflow. |

