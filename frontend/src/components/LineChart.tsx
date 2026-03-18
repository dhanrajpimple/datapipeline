/**
 * LineChart component - Displays time series weather data with city selection.
 */

import React, { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';

interface WeatherData {
  recorded_at: string;
  temperature: number | null;
  humidity: number | null;
  wind_speed: number | null;
}

interface LineChartProps {
  data: WeatherData[];
  selectedCity: string;
  onCityChange: (city: string) => void;
}

const CITIES = ['Mumbai', 'Delhi', 'London'];

export default function WeatherLineChart({ data, selectedCity, onCityChange }: LineChartProps) {
  const [localCity, setLocalCity] = useState(selectedCity);

  const handleCityChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
    const city = event.target.value;
    setLocalCity(city);
    onCityChange(city);
  };

  const formatTime = (timeStr: string) => {
    const date = new Date(timeStr);
    return date.toLocaleTimeString('en-US', { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  const getDotColor = (dataPoint: WeatherData) => {
    // This would be determined by quality_flag from the API
    // For now, using basic quality indicators
    const temp = dataPoint.temperature;
    if (temp === null) return '#9CA3AF'; // grey for missing
    if (temp > 35) return '#EF4444'; // red for hot
    if (temp < 10) return '#3B82F6'; // blue for cold
    return '#10B981'; // green for normal
  };

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length > 0) {
      const data = payload[0];
      return (
        <div className="bg-white p-3 border border border-gray-200 rounded shadow-lg">
          <p className="font-semibold text-gray-900">{label}</p>
          <p className="text-sm text-gray-600">
            Time: {formatTime(data.recorded_at)}
          </p>
          <div className="grid grid-cols-3 gap-2 mt-2">
            <div>
              <span className="text-sm text-gray-500">Temperature:</span>
              <span className="font-medium text-gray-900">
                {data.temperature !== null ? `${data.temperature}°C` : 'N/A'}
              </span>
            </div>
            <div>
              <span className="text-sm text-gray-500">Humidity:</span>
              <span className="font-medium text-gray-900">
                {data.humidity !== null ? `${data.humidity}%` : 'N/A'}
              </span>
            </div>
            <div>
              <span className="text-sm text-gray-500">Wind Speed:</span>
              <span className="font-medium text-gray-900">
                {data.wind_speed !== null ? `${data.wind_speed} m/s` : 'N/A'}
              </span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="bg-white rounded-lg shadow p-6 border border-gray-200">
      <div className="mb-4">
        <label htmlFor="city-select" className="block text-sm font-medium text-gray-700 mb-2">
          Select City
        </label>
        <select
          id="city-select"
          value={localCity}
          onChange={handleCityChange}
          className="w-full p-3 border border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
        >
          {CITIES.map(city => (
            <option key={city} value={city}>
              {city}
            </option>
          ))}
        </select>
      </div>

      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={data}
            margin={{
              top: 5,
              right: 30,
              left: 20,
              bottom: 5,
            }}
          >
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis 
              dataKey="recorded_at"
              tickFormatter={formatTime}
              tick={{ fontSize: 12 }}
            />
            <YAxis 
              yAxisId="left"
              orientation="left"
              tick={{ fontSize: 12 }}
              label={{ value: 'Temperature (°C)', position: 'insideLeft', style: { fontSize: 14 } }}
            />
            <YAxis 
              yAxisId="right"
              orientation="right"
              tick={{ fontSize: 12 }}
              label={{ value: 'Wind Speed (m/s)', position: 'insideRight', style: { fontSize: 14 } }}
            />
            <Tooltip content={<CustomTooltip />} />
            <Legend />
            <Line
              yAxisId="left"
              type="monotone"
              dataKey="temperature"
              stroke="#3B82F6"
              strokeWidth={2}
              dot={{ fill: '#3B82F6', r: 4 }}
              activeDot={{ r: 6 }}
            />
            <Line
              yAxisId="right"
              type="monotone"
              dataKey="wind_speed"
              stroke="#10B981"
              strokeWidth={2}
              dot={{ fill: '#10B981', r: 4 }}
              activeDot={{ r: 6 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {data.length === 0 && (
        <div className="text-center text-gray-500 mt-4">
          No data available for {localCity}. Try selecting a different city or check if the pipeline has run recently.
        </div>
      )}
    </div>
  );
}
