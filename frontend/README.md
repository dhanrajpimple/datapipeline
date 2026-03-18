# Weather Pipeline Dashboard

A modern React + TypeScript dashboard for visualizing real-time weather data pipeline metrics.

## Features

- **Real-time Updates**: WebSocket connection for live data streaming
- **Interactive Charts**: Time series visualization with Recharts
- **Pipeline Management**: Trigger and monitor pipeline runs
- **Responsive Design**: Works on desktop and mobile devices

## Tech Stack

- **Frontend**: React 18 + TypeScript + Vite
- **Styling**: Tailwind CSS (no UI libraries)
- **Charts**: Recharts for data visualization
- **Backend**: FastAPI with WebSocket support

## Quick Start

### Prerequisites

1. **Install dependencies:**
   ```bash
   cd frontend && npm install
   ```

2. **Start the backend:**
   ```bash
   cd .. && venv\Scripts\activate
   uvicorn api.main:app --reload
   ```

### Development

```bash
# Start development server
cd frontend && npm run dev
```

The dashboard will be available at `http://localhost:5173`

### Production Build

```bash
# Build for production
cd frontend && npm run build
```

The built files will be in the `dist/` directory.

## Project Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── StatsCards.tsx
│   │   ├── LineChart.tsx
│   │   └── RunLog.tsx
│   ├── hooks/
│   │   └── useWebSocket.ts
│   ├── App.tsx
│   ├── main.tsx
│   └── index.css
├── package.json
├── vite.config.ts
└── README.md
```

## API Integration

The dashboard connects to the FastAPI backend at `http://localhost:8000` and consumes:

- `GET /api/v1/stats` - Comprehensive statistics
- `GET /api/v1/data` - Time series data by city
- `GET /api/v1/runs` - Pipeline run history
- `POST /api/v1/runs/trigger` - Manual pipeline trigger
- `WebSocket /api/v1/ws/live` - Real-time updates

## Key Components

- **StatsCards**: Displays key metrics with visual indicators
- **LineChart**: Interactive time series chart with city selection
- **RunLog**: Historical pipeline runs with status tracking
- **useWebSocket**: Custom hook for WebSocket management

## Real-time Features

- Live connection status indicator
- Automatic data refresh on WebSocket updates
- Pipeline completion notifications
- Exponential reconnection on disconnect

The dashboard provides a complete view of your weather data pipeline with real-time monitoring and control capabilities.
