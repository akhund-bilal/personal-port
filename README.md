# RestoFlow - Multi-Tenant Restaurant SaaS Platform

A production-ready, multi-tenant SaaS platform for restaurants and service businesses.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     API Gateway (Traefik)                    │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Web App     │    │  Mobile Apps │    │  KDS/Tablet  │
│  (Next.js)   │    │  (Flutter)   │    │  (React PWA) │
└──────────────┘    └──────────────┘    └──────────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  FastAPI Core   │
                    │  (Monolithic)   │
                    └─────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  PostgreSQL  │    │    Redis     │    │   Firebase   │
│  (Database)  │    │  (Cache/Que) │    │  (Push Notif)│
└──────────────┘    └──────────────┘    └──────────────┘
```

## 📁 Project Structure

```
/workspace
├── backend/                 # FastAPI Backend
├── frontend/               # Next.js Admin Dashboard
├── kds/                    # Kitchen Display System
├── mobile/                 # Flutter Apps
├── docker-compose.yml
└── docs/                   # API Documentation
```

## 🚀 Quick Start

```bash
# Start all services
docker-compose up -d

# Access services
# - Admin Dashboard: http://localhost:3000
# - API Docs: http://localhost:8000/docs
# - KDS: http://localhost:3001
```

## 🔐 Default Credentials

- **Admin**: admin@restoflow.com / admin123
- **Tenant Admin**: tenant@demo.com / tenant123

## 🛠️ Tech Stack

- **Backend**: Python 3.11, FastAPI, SQLAlchemy, Pydantic
- **Database**: PostgreSQL 15
- **Cache**: Redis 7
- **Frontend**: Next.js 14, React, TailwindCSS
- **Mobile**: Flutter 3.x
- **Real-time**: WebSocket, Firebase Cloud Messaging
- **Deployment**: Docker, Docker Compose
