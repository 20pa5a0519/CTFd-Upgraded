# CTFd-Whale Platform

Full CTFd platform integrated with an updated CTFd-Whale plugin for managing Docker challenge instances.

## Quick Start

### 1. Build the Banking App (Target Image)
```bash
cd ../banking_app
docker build -t vulnerable-bank .
cd ../ctfd-whale-platform
```

### 2. Start the Platform
```bash
docker-compose up -d --build
```

### 3. Access CTFd
Open **http://localhost:8000** in your browser.

### 4. Initial Setup
1. Create an admin account via the CTFd setup wizard
2. Go to **Admin Panel** → **Plugins** → **CTFd Whale** → **Settings**
3. Configure these settings:

| Setting | Value |
|---|---|
| Docker API URL | `unix:///var/run/docker.sock` |
| Direct IP Address | `localhost` |
| Direct Minimum Port | `10000` |
| Direct Maximum Port | `10100` |
| Max Container Count | `100` |
| Max Renewal Times | `5` |
| Container Timeout | `3600` |

### 5. Create a Challenge
1. Go to **Admin** → **Challenges** → **Create**
2. Select type: **dynamic_docker**
3. Fill in:
   - **Name**: Secure Bank
   - **Category**: Web
   - **Docker Image**: `vulnerable-bank`
   - **Redirect Type**: Direct
   - **Redirect Port**: `80`
   - **Memory Limit**: `128m`
   - **CPU Limit**: `0.5`
   - **Value**: `500`
   - **Decay**: `10`
   - **Minimum**: `100`

### 6. Play!
1. Log in as a regular user
2. Click on the "Secure Bank" challenge
3. Click **"Launch an instance"**
4. You'll see target details like `localhost:10042`
5. Navigate to `http://localhost:10042` in your browser
6. Exploit the vulnerable banking app (hint: `admin` / `password123`)
7. Get the flag from the dashboard
8. Submit the flag in CTFd
9. Click **"Destroy this instance"** when done

## Architecture
```
┌─────────────────────────────────────────┐
│  docker-compose                         │
│  ┌───────────┐ ┌────┐ ┌──────┐         │
│  │  CTFd     │ │ DB │ │ Redis│         │
│  │  + Whale  │ │    │ │      │         │
│  │  Plugin   │ └────┘ └──────┘         │
│  └─────┬─────┘                         │
│        │ Docker Socket                  │
│        ▼                                │
│  ┌──────────────────┐                   │
│  │ Challenge Docker  │ ← vulnerable-bank│
│  │ Containers        │   (port mapped)  │
│  └──────────────────┘                   │
└─────────────────────────────────────────┘
```

## Stopping
```bash
docker-compose down
```
