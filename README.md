<div align="center">

# 🔋 Li-Ion Track

## Lithium-Ion Battery Collection & Recycling Tracking System

### 🌱 Smart Collection • Digital Tracking • Sustainable Recycling

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS](https://img.shields.io/badge/CSS-1572B6?style=for-the-badge&logo=css&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=for-the-badge&logo=leaflet&logoColor=white)
![OpenStreetMap](https://img.shields.io/badge/OpenStreetMap-7EBC6F?style=for-the-badge&logo=openstreetmap&logoColor=white)

![Project](https://img.shields.io/badge/Project-Academic-8A2BE2?style=flat-square)
![Domain](https://img.shields.io/badge/Domain-Environment-00A86B?style=flat-square)
![Architecture](https://img.shields.io/badge/Architecture-Full_Stack-0078D4?style=flat-square)
![GIS](https://img.shields.io/badge/GIS-Enabled-FF6600?style=flat-square)
![Database](https://img.shields.io/badge/Database-SQLite-008080?style=flat-square)

**An integrated web-based solution for responsible battery collection,
lifecycle tracking and sustainable recycling.**

</div>

---

# 🎬 Project Demonstration

<div align="center">

    
https://github.com/user-attachments/assets/ef30151f-779b-41dd-95cd-951fffa1db05


### 🔋 Experience Li-Ion Track in Action


[![Watch Full HD Demo](https://img.shields.io/badge/▶_WATCH_FULL_HD_PROJECT_DEMO-FF0000?style=for-the-badge&logo=googledrive&logoColor=white)](https://drive.google.com/file/d/1ybY6XhsHV-1oxou5m5MLig_VNDE0K7Nc/view?usp=sharing)

**Click the button above to watch the complete project demonstration.**


<div align="center">

[![Live Demo](https://img.shields.io/badge/🚀_LIVE_DEMO-00C853?style=for-the-badge)]((https://liion-track-snehaa08x.onrender.com/))

</div>


![Quality](https://img.shields.io/badge/Video-Full_HD_1080p-0057FF?style=flat-square)
![Demo](https://img.shields.io/badge/Demo-Complete_Walkthrough-00A86B?style=flat-square)

</div>

### 📌 Demonstration Highlights

- 🔐 User Authentication and Role-Based Login
- 📊 Interactive Administrative Dashboard
- 🗺️ GIS-Based Interactive Mapping
- 📍 Nearest Collection Centre Identification
- 👤 Citizen Pickup Request Management
- 🔋 Battery Batch Tracking
- 🚛 Transportation and Shipment Management
- ♻️ Recycling and Material Recovery
- 📡 Live Monitoring
- 📈 Reports and Analytics

---

# 📖 Table of Contents

- [Project Overview](#-project-overview)
- [Problem Statement](#-problem-statement)
- [Project Objectives](#-project-objectives)
- [Key Features](#-key-features)
- [Project Workflow](#-project-workflow)
- [User Modules](#-user-modules)
- [System Architecture](#-system-architecture)
- [Technology Stack](#-technology-stack)
- [Algorithm Used](#-algorithm-used)
- [Database Design](#-database-design)
- [Project Structure](#-project-structure)
- [Installation and Setup](#-installation-and-setup)
- [Demo Accounts](#-demo-accounts)
- [Team Members](#-team-members)
- [Environmental Impact](#-environmental-impact)
- [Future Scope](#-future-scope)

---

# 🌍 Project Overview

**Li-Ion Track** is a full-stack web application designed
to manage the collection, transportation, monitoring and
recycling of lithium-ion batteries.

The system integrates Geographic Information Systems (GIS),
database management, interactive dashboards and role-based
authentication to provide complete battery lifecycle tracking.

It connects citizens, collection staff, authorised recyclers
and administrators through a centralised digital platform.

The application aims to improve transparency, accountability
and efficiency in electronic waste management while promoting
environmental sustainability.

---

# 🚩 Problem Statement

The increasing use of lithium-ion batteries in electric
vehicles, smartphones, laptops and other electronic devices
has created a growing need for responsible battery waste
management.

Improper disposal of batteries can contribute to environmental
pollution, resource wastage and safety hazards.

### Existing Challenges

- Lack of organised battery collection systems.
- Difficulty identifying nearby collection centres.
- Limited transparency in recycling operations.
- Inefficient coordination between stakeholders.
- Lack of centralised battery records.
- Difficulty monitoring transportation and recycling.
- Limited awareness of responsible battery disposal.

### 💡 Proposed Solution

Li-Ion Track provides a centralised digital platform that
combines GIS mapping, database management and lifecycle
tracking to simplify battery collection and recycling
operations.

---

# 🎯 Project Objectives

- Promote responsible lithium-ion battery disposal.
- Digitise battery collection and recycling records.
- Identify nearby battery collection centres using GIS.
- Maintain end-to-end battery traceability.
- Improve coordination between collection staff and recyclers.
- Monitor battery transportation and recycling activities.
- Track recovered materials.
- Support environmental sustainability.
- Encourage circular economy practices.

---

# ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🔐 Authentication | Role-based login and access control |
| 📊 Dashboard | Interactive statistics and analytics |
| 🗺️ GIS Mapping | Geographical visualisation of collection centres |
| 📍 Nearest Centre | Haversine-based distance calculation |
| 🔋 Battery Tracking | Unique batch identification and tracing |
| 👤 Citizen Portal | Online pickup request submission |
| 🚛 Transportation | Shipment and delivery tracking |
| ♻️ Recycling | Recycling and material recovery records |
| 📡 Live Monitoring | Monitoring readings and operational updates |
| 📝 Audit Logs | Historical activity records |
| 📥 CSV Export | Downloadable reports |
| 🖨️ Print Reports | Printable reports and PDF export |

---

# 🔄 Project Workflow

The system follows a structured workflow from battery
collection to final recycling and material recovery.

```mermaid
flowchart TD
    A[Citizen Registration and Login] --> B[Find Nearest Collection Centre]
    B --> C[Submit Pickup Request]
    C --> D[Battery Collection]
    D --> E[Battery Data Recording]
    E --> F[Battery Sorting]
    F --> G[Transportation]
    G --> H[Recycler Receives Battery]
    H --> I[Battery Recycling]
    I --> J[Material Recovery]
    J --> K[Reports and Analytics]

    style A fill:#2563EB,color:#fff
    style B fill:#0891B2,color:#fff
    style C fill:#7C3AED,color:#fff
    style D fill:#059669,color:#fff
    style E fill:#D97706,color:#fff
    style F fill:#EA580C,color:#fff
    style G fill:#DB2777,color:#fff
    style H fill:#6366F1,color:#fff
    style I fill:#16A34A,color:#fff
    style J fill:#0D9488,color:#fff
    style K fill:#1E40AF,color:#fff
```

## 🔋 Six-Stage Battery Lifecycle

| Stage | Status | Description |
|:-----:|--------|-------------|
| 01 | 🟢 Collected | Batteries are collected from citizens. |
| 02 | 🔵 Recorded | Battery details are stored in the database. |
| 03 | 🟡 Sorted | Batteries are classified according to type and condition. |
| 04 | 🟠 Transported | Batches are transferred to recycling centres. |
| 05 | 🟣 Received | Recyclers confirm the arrival of battery batches. |
| 06 | 🟢 Recycled | Recycling results and recovered materials are recorded. |

The backend validates each status transition to maintain
an organised and traceable recycling process.

---

# 👥 User Modules

## 👤 1. Citizen Portal

- User registration and login.
- View nearby battery collection centres.
- Submit battery pickup requests.
- Track collection request status.
- Access geographical collection information.

## 👷 2. Collection Staff Portal

- Manage citizen pickup requests.
- Register collected batteries.
- Record battery quantity, weight and condition.
- Create and manage battery batches.
- Update sorting and transportation status.
- Coordinate with recycling centres.

## ♻️ 3. Authorised Recycler Portal

- View incoming battery shipments.
- Confirm battery batch receipt.
- Update recycling progress.
- Record recovered materials.
- Maintain recycling records.

## 🛡️ 4. Administrator Dashboard

- Monitor the complete battery lifecycle.
- Manage users and collection locations.
- View collection and recycling statistics.
- Monitor active shipments.
- Access operational alerts and audit logs.
- Generate and download reports.

---

# 🏗️ System Architecture

```mermaid
flowchart TD

    A[Citizen] --> E[Web Application]
    B[Collection Staff] --> E
    C[Recycler] --> E
    D[Administrator] --> E

    E <--> F[Python REST API]
    F <--> G[SQLite Database]
    F --> H[Authentication Module]
    F --> I[Haversine Algorithm]
    E --> J[GIS Mapping]
    J --> K[Leaflet and OpenStreetMap]
    F --> L[Analytics and Reports]

    style A fill:#2563EB,color:#fff
    style B fill:#059669,color:#fff
    style C fill:#D97706,color:#fff
    style D fill:#DC2626,color:#fff
    style E fill:#7C3AED,color:#fff
    style F fill:#0891B2,color:#fff
    style G fill:#DB2777,color:#fff
    style H fill:#4338CA,color:#fff
    style I fill:#16A34A,color:#fff
    style J fill:#0D9488,color:#fff
    style K fill:#15803D,color:#fff
    style L fill:#EA580C,color:#fff
```

### Architecture Components

- **Presentation Layer:** User interface and interactive dashboards.
- **Application Layer:** Python backend and business logic.
- **Database Layer:** SQLite database and relational records.
- **GIS Layer:** Geographical mapping and distance calculation.
- **Authentication Layer:** Token-based authentication and role permissions.

---

# 💻 Technology Stack

<div align="center">

### Frontend

![HTML](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS](https://img.shields.io/badge/CSS-1572B6?style=for-the-badge&logo=css&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)

### Backend & Database

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

### GIS & Mapping

![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=for-the-badge&logo=leaflet&logoColor=white)
![OpenStreetMap](https://img.shields.io/badge/OpenStreetMap-7EBC6F?style=for-the-badge&logo=openstreetmap&logoColor=white)

### Development Tools

![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)
![Antigravity](https://img.shields.io/badge/Google_Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white)

</div>

| Technology | Purpose |
|------------|---------|
| HTML5 | Application structure |
| CSS | User interface and styling |
| JavaScript | Interactive functionality |
| Python | Backend processing |
| SQLite | Database management |
| Leaflet.js | Interactive geographical maps |
| OpenStreetMap | Geographical map data |
| REST API | Frontend and backend communication |
| Haversine Algorithm | Distance calculation |
| Google Antigravity | Development environment |
| GitHub | Source code management |

---

# 🗺️ GIS Mapping System

The GIS module provides interactive geographical
visualisation of battery collection and recycling activities.

### Available Map Layers

- 📍 Battery Collection Centres
- 🏭 Authorised Recycling Centres
- 📦 Battery Batches
- 🚛 Transportation Routes
- 🙋 Citizen Pickup Requests
- 🌐 Service Coverage Areas

### GIS Functionalities

- Interactive map navigation.
- Location-based searching.
- Marker visualisation.
- Layer visibility controls.
- Status-based filtering.
- Nearest collection centre identification.
- Geographical distance measurement.

---

# 🧠 Algorithm Used

## Haversine Algorithm

The Haversine algorithm calculates the approximate
great-circle distance between two geographical coordinates.

It is used to identify the nearest battery collection
centre from a selected location.

### Mathematical Formula

$$
a = \sin^2\left(\frac{\Delta\phi}{2}\right)
+ \cos(\phi_1)\cos(\phi_2)
\sin^2\left(\frac{\Delta\lambda}{2}\right)
$$

$$
c = 2\operatorname{atan2}(\sqrt{a},\sqrt{1-a})
$$

$$
d = R \times c
$$

Where:

- **R** = Earth's approximate radius (6371 km)
- **φ** = Latitude in radians
- **λ** = Longitude in radians
- **d** = Distance between two geographical locations

### Algorithm Workflow

```mermaid
flowchart LR
    A[User Location] --> B[Collection Centre Coordinates]
    B --> C[Calculate Distance]
    C --> D[Compare Distances]
    D --> E[Display Nearest Centre]

    style A fill:#2563EB,color:#fff
    style B fill:#7C3AED,color:#fff
    style C fill:#EA580C,color:#fff
    style D fill:#0891B2,color:#fff
    style E fill:#16A34A,color:#fff
```

### Time Complexity

- Distance calculation for one centre: **O(1)**
- Finding the nearest among n centres using linear search: **O(n)**

> The calculated geographical distance may differ from
> actual road travel distance.

---

# 🗄️ Database Design

The project uses SQLite, a lightweight relational database,
to store and manage battery lifecycle information.

| Table Name | Description |
|------------|-------------|
| `users` | User accounts and authentication information |
| `collection_points` | Collection and recycling locations |
| `collection_requests` | Citizen pickup requests |
| `batches` | Battery batch details |
| `batteries` | Individual battery records |
| `shipments` | Transportation information |
| `recycling_records` | Recycling and recovery details |
| `audit_logs` | Historical system activities |
| `telemetry_readings` | Monitoring and sensor readings |

The database is automatically initialised with sample
records during the first application run.

---

# 📊 Dashboard and Analytics

The administrative dashboard provides insights into:

- Total battery batches.
- Total battery units.
- Total collected weight.
- Recovered material weight.
- Active shipments.
- Pending pickup requests.
- Collection hub statistics.
- Recycling progress.
- Operational alerts.
- Battery lifecycle distribution.

---

# 🔌 REST API Endpoints

| Method | Endpoint | Functionality |
|--------|----------|---------------|
| GET | `/api/health` | Server health check |
| POST | `/api/auth/register` | User registration |
| POST | `/api/auth/login` | User authentication |
| GET | `/api/auth/me` | Current user information |
| GET | `/api/points` | Collection centre information |
| GET | `/api/requests` | Collection requests |
| GET | `/api/batches` | Battery batch information |
| GET | `/api/shipments` | Shipment records |
| GET | `/api/dashboard` | Dashboard statistics |
| GET | `/api/monitor/live` | Monitoring information |
| GET | `/api/reports/csv` | CSV report generation |

---

# 📂 Project Structure

```text
Li-Battery-collection-/
│
├── backend/
│   ├── app.py          # Python server and REST APIs
│   ├── auth.py         # Authentication and tokens
│   └── db.py           # Database configuration
│
├── frontend/
│   ├── index.html      # Main application interface
│   ├── styles.css      # Styling and layout
│   └── app.js          # Application logic and GIS
│
├── README.md           # Project documentation
└── run.bat             # Windows application launcher
```

---

# 🚀 Installation and Setup

## Prerequisites

- Python 3.10 or higher
- Modern web browser
- Internet connection for external map resources

## Step 1 — Clone the Repository

```bash
git clone https://github.com/snehaa08x/Li-Battery-collection-.git
```

Alternatively, download the repository as a ZIP file
and extract it.

## Step 2 — Navigate to the Project

```bash
cd Li-Battery-collection-
```

## Step 3 — Start the Backend Server

```bash
python backend/app.py
```

## Step 4 — Open the Application

```text
http://127.0.0.1:8000
```

### Windows Quick Start

Double-click the following file:

```text
run.bat
```

The application uses Python's standard library and
requires no external pip dependencies.

---

# 🔑 Demo Accounts

| Role | Email |
|------|-------|
| 🛡️ Administrator | `admin@liiontrack.in` |
| 👷 Collection Staff | `staff@liiontrack.in` |
| 👤 Citizen | `citizen@liiontrack.in` |
| ♻️ Authorised Recycler | `recycler@liiontrack.in` |

---

# 👩‍💻 Team Members

<div align="center">

### MIT Academy of Engineering, Alandi, Pune

**Department of Information Technology**

</div>

| Sr. No. | Team Member |
|:------:|-------------|
| 01 | Anjali Bandare |
| 02 | [Sneha Chakure](https://github.com/snehaa08x) |
| 03 | Krishna Machundre |
| 04 | Suyog Pawar |

## 🤝 Team Contributions

The project covers the following collaborative
development areas:

- Frontend development and interface design.
- Backend development and REST API integration.
- Database design and management.
- GIS mapping and Haversine algorithm implementation.
- Authentication and user management.
- Battery lifecycle and shipment tracking.
- Application testing and debugging.
- Research, documentation and presentation.

---

# 🌱 Environmental Impact

The project aims to support:

- Responsible electronic waste management.
- Improved lithium-ion battery recycling.
- Reduced environmental pollution.
- Sustainable resource utilisation.
- Better material recovery tracking.
- Transparent recycling operations.
- Circular economy initiatives.

## 🌐 Sustainable Development Goals

<div align="center">

![SDG11](https://img.shields.io/badge/SDG_11-Sustainable_Cities-F99D26?style=for-the-badge)

![SDG12](https://img.shields.io/badge/SDG_12-Responsible_Consumption-BF8B2E?style=for-the-badge)

![SDG13](https://img.shields.io/badge/SDG_13-Climate_Action-3F7E44?style=for-the-badge)

</div>

---

# 🔮 Future Scope

- [ ] IoT-based battery condition monitoring.
- [ ] QR code-based battery identification.
- [ ] AI-based battery classification.
- [ ] Intelligent transportation route optimisation.
- [ ] Android and iOS application development.
- [ ] Cloud database integration.
- [ ] Automated email and SMS notifications.
- [ ] Carbon footprint estimation.
- [ ] Multilingual user interface.
- [ ] Integration with authorised recycling agencies.
- [ ] Predictive analytics for battery waste generation.

---

# 🎓 Academic Information

| Particular | Details |
|------------|---------|
| Project Name | Li-Ion Track |
| Institute | MIT Academy of Engineering |
| Department | Information Technology |
| Subject | Environmental Studies |
| Project Type | Full-Stack Web Application |
| Domain | Environmental Sustainability |
| Architecture | Client-Server Architecture |
| Development Approach | Team Project |

---

<div align="center">

## 🌿 Track Every Battery. Support Responsible Recycling.

**A step towards smarter and more sustainable battery waste management.**

---

### Made with 💚 by Team Li-Ion Track

MIT Academy of Engineering, Alandi, Pune

![Python](https://img.shields.io/badge/Built_with-Python-blue?style=flat-square)
![GIS](https://img.shields.io/badge/Powered_by-GIS-green?style=flat-square)
![Environment](https://img.shields.io/badge/Focus-Sustainability-00A86B?style=flat-square)

---

⭐ If you find this project useful, consider starring the repository.

</div>
