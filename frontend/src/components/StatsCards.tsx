/**
 * StatsCards component - Displays key metrics in card format.
 */

import React from 'react';

interface StatsProps {
  totalRecords: number;
  lastRunStatus: 'completed' | 'failed' | 'running' | null;
  dataQualityPercentage: number;
  lastUpdated: string;
}

export default function StatsCards({ 
  totalRecords, 
  lastRunStatus, 
  dataQualityPercentage, 
  lastUpdated 
}: StatsProps) {
  const getStatusColor = (status: string | null) => {
    switch (status) {
      case 'completed':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'failed':
        return 'bg-red-100 text-red-800 border-red-200';
      case 'running':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getStatusBadge = (status: string | null) => {
    switch (status) {
      case 'completed':
        return 'bg-green-500 text-white';
      case 'failed':
        return 'bg-red-500 text-white';
      case 'running':
        return 'bg-yellow-500 text-white';
      default:
        return 'bg-gray-500 text-white';
    }
  };

  const getQualityColor = (percentage: number) => {
    if (percentage >= 90) return 'text-green-600';
    if (percentage >= 70) return 'text-yellow-600';
    return 'text-red-600';
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      {/* Total Records Card */}
      <div className="bg-white rounded-lg shadow p-6 border border-gray-200">
        <div className="flex items-center">
          <div className="p-3 bg-blue-100 rounded-full">
            <svg className="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h6a2 2 0 002-2zm0 2v6a2 2 0 002 2h6a2 2 0 002-2v-6a2 2 0 00-2-2z" />
            </svg>
          </div>
          <div className="ml-4">
            <p className="text-sm font-medium text-gray-600">Total Records</p>
            <p className="text-2xl font-bold text-gray-900">{totalRecords.toLocaleString()}</p>
          </div>
        </div>
      </div>

      {/* Last Run Status Card */}
      <div className="bg-white rounded-lg shadow p-6 border border-gray-200">
        <div className="flex items-center">
          <div className="p-3 bg-gray-100 rounded-full">
            <svg className="w-6 h-6 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m0 0l-3-3m3 3v4m0 6l-3-3m0 0l-3 3" />
            </svg>
          </div>
          <div className="ml-4">
            <p className="text-sm font-medium text-gray-600">Last Run Status</p>
            <div className="flex items-center mt-1">
              <span className={`px-3 py-1 rounded-full text-xs font-semibold ${getStatusBadge(lastRunStatus)}`}>
                {lastRunStatus ? lastRunStatus.toUpperCase() : 'NO RUNS'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Data Quality Card */}
      <div className="bg-white rounded-lg shadow p-6 border border-gray-200">
        <div className="flex items-center">
          <div className="p-3 bg-purple-100 rounded-full">
            <svg className="w-6 h-6 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2m0 0l-2-2m6 12l2 2m0 0l-2-2M3 12l6-2m0 0l-6 2" />
            </svg>
          </div>
          <div className="ml-4">
            <p className="text-sm font-medium text-gray-600">Data Quality (24h)</p>
            <div className="flex items-center mt-1">
              <div className="flex items-baseline">
                <span className={`text-2xl font-bold ${getQualityColor(dataQualityPercentage)}`}>
                  {dataQualityPercentage.toFixed(1)}%
                </span>
                <span className="ml-2 text-sm text-gray-500">OK rows</span>
              </div>
              <div className="w-16 bg-gray-200 rounded-full h-2 ml-2">
                <div 
                  className={`h-2 rounded-full ${getQualityColor(dataQualityPercentage)}`}
                  style={{ width: `${dataQualityPercentage}%` }}
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Last Updated Card */}
      <div className="bg-white rounded-lg shadow p-6 border border-gray-200">
        <div className="flex items-center">
          <div className="p-3 bg-green-100 rounded-full">
            <svg className="w-6 h-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m0 0l-3-3m3 3v4m0 6l-3-3m0 0l-3 3" />
            </svg>
          </div>
          <div className="ml-4">
            <p className="text-sm font-medium text-gray-600">Last Updated</p>
            <p className="text-lg font-semibold text-gray-900">{lastUpdated}</p>
            <p className="text-sm text-gray-500">Real-time data</p>
          </div>
        </div>
      </div>
    </div>
  );
}
