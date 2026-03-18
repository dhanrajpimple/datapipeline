/**
 * Main App component - Layout and orchestration of the dashboard.
 */

import React, { useState, useEffect } from 'react';
import { useWebSocket } from './hooks/useWebSocket';
import StatsCards from './components/StatsCards';
import LineChart from './components/LineChart';
import RunLog from './components/RunLog';

interface StatsData {
  latest_weather?: Array<{
    city: string;
    temperature: number | null;
    humidity: number | null;
    wind_speed: number | null;
    recorded_at: string | null;
  }>;
  last_pipeline_run?: {
    id: number;
    status: string;
    started_at: string;
    duration_seconds: number | null;
    rows_loaded: number;
    rows_failed: number;
  };
  data_quality_summary?: {
    ok: number;
    outlier: number;
    missing: number;
  };
  connected_clients: number;
}

interface WeatherData {
  recorded_at: string;
  temperature: number | null;
  humidity: number | null;
  wind_speed: number | null;
}

interface PipelineRunData {
  id: number;
  status: string;
  started_at: string;
  duration_seconds: number | null;
  rows_extracted: number;
  rows_loaded: number;
  rows_failed: number;
  error_message: string | null;
}

export default function App() {
  const [selectedCity, setSelectedCity] = useState<string>('Mumbai');
  const [stats, setStats] = useState<StatsData | null>(null);
  const [chartData, setChartData] = useState<WeatherData[]>([]);
  const [runs, setRuns] = useState<PipelineRunData[]>([]);

  // WebSocket connection
  const { data: wsData, status: wsStatus, sendMessage } = useWebSocket('ws://localhost:8000/api/v1/ws/live');

  // Handle WebSocket data updates
  useEffect(() => {
    if (wsData && wsData.type === 'stats_update') {
      setStats(wsData);
    }
  }, [wsData]);

  // Fetch initial data on mount
  useEffect(() => {
    const fetchInitialData = async () => {
      try {
        // Fetch initial stats
        const statsResponse = await fetch('http://localhost:8000/api/v1/stats');
        const statsData = await statsResponse.json();
        setStats(statsData);

        // Fetch initial chart data for default city
        const chartResponse = await fetch(`http://localhost:8000/api/v1/data?city=${selectedCity}&hours=24`);
        const chartData = await chartResponse.json();
        setChartData(chartData.data);

        // Fetch initial runs
        const runsResponse = await fetch('http://localhost:8000/api/v1/runs?limit=20');
        const runsData = await runsResponse.json();
        setRuns(runsData.runs);
      } catch (error) {
        console.error('Failed to fetch initial data:', error);
      }
    };

    fetchInitialData();
  }, []);

  const handleCityChange = (city: string) => {
    setSelectedCity(city);
    
    // Fetch new chart data when city changes
    fetch(`http://localhost:8000/api/v1/data?city=${city}&hours=24`)
      .then(response => response.json())
      .then(data => setChartData(data.data))
      .catch(error => console.error('Failed to fetch chart data:', error));
  };

  const handleTriggerPipeline = () => {
    fetch('http://localhost:8000/api/v1/runs/trigger', {
      method: 'POST'
    })
      .then(response => response.json())
      .then(data => {
        console.log('Pipeline triggered:', data);
        // Optionally show a notification
        alert('Pipeline run triggered successfully!');
      })
      .catch(error => console.error('Failed to trigger pipeline:', error));
  };

  const getConnectionColor = () => {
    switch (wsStatus) {
      case 'connected':
        return 'bg-green-500';
      case 'connecting':
        return 'bg-yellow-500';
      case 'disconnected':
        return 'bg-red-500';
      default:
        return 'bg-gray-500';
    }
  };

  // Calculate data quality percentage
  const dataQualityPercentage = stats?.data_quality_summary 
    ? Math.round((stats.data_quality_summary.ok / (stats.data_quality_summary.ok + stats.data_quality_summary.outlier + stats.data_quality_summary.missing)) * 100)
    : 0;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center">
              <h1 className="text-2xl font-bold text-gray-900">Weather Pipeline Dashboard</h1>
              <div className="ml-4 flex items-center">
                <span className="text-sm text-gray-500">Live Connection:</span>
                <div className={`w-3 h-3 rounded-full ${getConnectionColor()}`} />
                <span className="ml-2 text-sm font-medium">
                  {wsStatus === 'connected' ? 'Connected' : wsStatus === 'connecting' ? 'Connecting...' : 'Disconnected'}
                </span>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Stats Cards - Full width */}
          <div className="lg:col-span-3">
            {stats && (
              <StatsCards
                totalRecords={stats.latest_weather ? stats.latest_weather.length * 24 : 0} // Estimate
                lastRunStatus={stats.last_pipeline_run?.status || null}
                dataQualityPercentage={dataQualityPercentage}
                lastUpdated={new Date().toLocaleTimeString()}
              />
            )}
          </div>

          {/* Line Chart - 2/3 width */}
          <div className="lg:col-span-2">
            <LineChart
              data={chartData}
              selectedCity={selectedCity}
              onCityChange={handleCityChange}
            />
          </div>

          {/* Run Log - Full width */}
          <div className="lg:col-span-3 lg:col-span-2 mt-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">Pipeline Activity</h2>
              <button
                onClick={handleTriggerPipeline}
                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-md text-sm font-medium transition-colors"
              >
                Trigger Pipeline Run
              </button>
            </div>
            <RunLog runs={runs} />
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="text-center text-sm text-gray-500">
            <p>© 2026 Weather Pipeline Dashboard. Real-time updates via WebSocket.</p>
            <p className="mt-1">
              API: <a href="http://localhost:8000/docs" className="text-blue-600 hover:underline" target="_blank" rel="noopener noreferrer">
                http://localhost:8000/docs
              </a>
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
