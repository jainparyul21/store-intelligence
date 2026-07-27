# 🛒 Store Intelligence System

Hi, sooo...this is AI-powered retail analytics platform that transforms CCTV footage into actionable business insights using computer vision. The system detects and tracks customers in real time, analyzes their movement and shopping behavior, and presents key metrics through an interactive dashboard to help retailers improve operations and customer experience.

---

## ✨ Features

- 🎥 Real-time customer detection and tracking using YOLOv8
- 👥 Foot traffic and occupancy monitoring
- ⏱️ Customer dwell time analysis
- 🛍️ Shopping funnel visualization
- 🚨 Crowd spike and anomaly detection
- 📊 Interactive analytics dashboard
- ⚡ REST APIs built with FastAPI
- 🐳 Dockerized deployment

---

## 🏗️ System Architecture

```text
                 CCTV Camera Feed
                        │
                        ▼
          YOLOv8 + OpenCV Detection Pipeline
                        │
                        ▼
        Retail Analytics Engine (Python)
                        │
        ┌───────────────┼────────────────┐
        │               │                │
        ▼               ▼                ▼
  Foot Traffic     Dwell Time      Occupancy
        │
        ▼
          SQLite Database
                │
                ▼
         FastAPI REST Backend
                │
                ▼
      React Dashboard + Nginx
                │
                ▼
  Analytics • Funnel • Events • Alerts
```

---

## 🛠️ Tech Stack

| Layer | Technologies |
|-------|--------------|
| Computer Vision | Python, YOLOv8, OpenCV |
| Backend | FastAPI, SQLite |
| Frontend | React, TypeScript |
| Visualization | Recharts |
| Deployment | Docker, Docker Compose, Nginx |

---

## 📸 Dashboard

| Overview | Customer Funnel |
|-----------|-----------------|
| ![](assets/overview.png) | ![](assets/funnel.png) |

| Anomaly Detection | Event Logs |
|-------------------|------------|
| ![](assets/anomalies.png) | ![](assets/events.png) |

---

## 📂 Project Structure

```text
store-intelligence/
├── api/
├── dashboard/
├── pipeline/
├── database/
├── nginx/
├── assets/
├── docker-compose.yml
└── README.md
```

---

## 🚀 Getting Started

```bash
git clone https://github.com/jainparyul21/store-intelligence.git
cd store-intelligence
docker compose up --build
```

- **Dashboard:** `http://localhost:3000`
- **API Docs:** `http://localhost:8000/docs`

---

## 📈 Analytics Generated

- Foot Traffic
- Live Occupancy
- Average Dwell Time
- Shopping Funnel
- Conversion Rate
- Event Timeline
- AI-based Anomaly Detection

---

## 👨‍💻 Author

**Paryul Jain**  
B.Tech Graduate | Full Stack Developer | AI Engineer
