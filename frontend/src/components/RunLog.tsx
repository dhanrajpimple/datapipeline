/**
 * RunLog component - Displays pipeline run history with status indicators.
 */

import React, { useState, useEffect } from 'react';

interface PipelineRun {
  id: number;
  status: string;
  started_at: string;
  duration_seconds: number | null;
  rows_extracted: number;
  rows_loaded: number;
  rows_failed: number;
  error_message: string | null;
}

interface RunLogProps {
  runs: PipelineRun[];
}

export default function RunLog({ runs }: RunLogProps) {
  const [lastRefresh, setLastRefresh] = useState<Date>(new Date());

  useEffect(() => {
    // Auto-refresh every 60 seconds
    const interval = setInterval(() => {
      setLastRefresh(new Date());
      // This would trigger a refetch in a real app
      window.location.reload();
    }, 60000);

    return () => clearInterval(interval);
  }, []);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'text-green-600';
      case 'failed':
        return 'text-red-600';
      case 'running':
        return 'text-yellow-600';
      default:
        return 'text-gray-600';
    }
  };

  const getStatusBgColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'bg-green-100';
      case 'failed':
        return 'bg-red-100';
      case 'running':
        return 'bg-yellow-100';
      default:
        return 'bg-gray-100';
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return 'bg-green-500 text-white px-2 py-1 text-xs font-semibold rounded-full';
      case 'failed':
        return 'bg-red-500 text-white px-2 py-1 text-xs font-semibold rounded-full';
      case 'running':
        return 'bg-yellow-500 text-white px-2 py-1 text-xs font-semibold rounded-full animate-pulse';
      default:
        return 'bg-gray-500 text-white px-2 py-1 text-xs font-semibold rounded-full';
    }
  };

  const formatDuration = (seconds: number | null) => {
    if (seconds === null) return 'N/A';
    if (seconds < 60) return `${seconds}s`;
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
    return `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m`;
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleString();
  };

  return (
    <div className="bg-white rounded-lg shadow p-6 border border-gray-200">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-gray-900">Pipeline Run History</h2>
        <div className="flex items-center text-sm text-gray-500">
          <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v2a1 1 0 00-1-1h2a1 1 0 001-1V5a1 1 0 00-1-1H4a1 1 0 00-1 1v-2a1 1 0 002 2h2a1 1 0 002 2V7a1 1 0 002-2z" />
          </svg>
          Auto-refresh every 60s
          <span className="ml-1">Last: {lastRefresh.toLocaleTimeString()}</span>
        </div>
      </div>

      {runs.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <svg className="w-12 h-12 mx-auto text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 0l-6 6m6-6v6a2 2 0 00-2-2h6a2 2 0 002-2z" />
          </svg>
          <p className="mt-2">No pipeline runs found</p>
          <p className="text-sm">Run the pipeline or check if there are any connection issues.</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  #
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Started At
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Duration
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Extracted
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Loaded
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Failed
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Error
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {runs.map((run, index) => (
                <tr key={run.id} className={index % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    {run.id}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getStatusBadge(run.status)}`}>
                        {run.status.toUpperCase()}
                      </span>
                      {run.status === 'running' && (
                        <svg className="w-3 h-3 ml-2 text-white animate-spin" fill="none" viewBox="0 0 24 24">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                          <path fill="currentColor" d="M4 12a8 8 0 018 8v4a2 2 0 002 2h2a2 2 0 002-2z"></path>
                        </svg>
                      )}
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {formatDate(run.started_at)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {formatDuration(run.duration_seconds)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    {run.rows_extracted.toLocaleString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    {run.rows_loaded.toLocaleString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    {run.rows_failed.toLocaleString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 max-w-xs">
                    {run.error_message ? (
                      <div className="group relative">
                        <button
                          className="text-blue-600 hover:text-blue-800 text-xs font-medium"
                          onClick={() => alert(`Error details:\n${run.error_message}`)}
                        >
                          View Error
                        </button>
                        <div className="absolute bottom-full left-1/2 transform translate-x-1/2 w-0 h-0 group-hover:block">
                          <div className="bg-gray-800 text-white text-xs rounded p-2 shadow-lg z-10">
                            {run.error_message}
                          </div>
                        </div>
                      </div>
                    ) : (
                      <span className="text-gray-400">-</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
