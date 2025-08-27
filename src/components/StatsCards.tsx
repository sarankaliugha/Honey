import React from 'react';
import { Shield, Terminal, FileText, Users, Activity, AlertTriangle } from 'lucide-react';

interface StatsCardsProps {
  stats: {
    total_connections: number;
    total_commands: number;
    total_files: number;
    active_sessions: {
      active_count: number;
      max_sessions: number;
    };
  };
  activeSessions: any[];
}

const StatsCards: React.FC<StatsCardsProps> = ({ stats, activeSessions }) => {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      {/* Active Threats */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-600">Active Threats</p>
            <div className="flex items-baseline space-x-2">
              <p className="text-3xl font-bold text-red-600">{activeSessions.length}</p>
              <p className="text-sm text-gray-500">/ {stats.active_sessions.max_sessions}</p>
            </div>
          </div>
          <div className="bg-red-100 p-3 rounded-lg">
            <AlertTriangle className="w-6 h-6 text-red-600" />
          </div>
        </div>
        <div className="mt-4">
          <div className="flex items-center space-x-2">
            <div className={`w-2 h-2 rounded-full ${activeSessions.length > 0 ? 'bg-red-400 animate-pulse' : 'bg-green-400'}`}></div>
            <span className="text-sm text-gray-600">
              {activeSessions.length > 0 ? 'Under Attack' : 'Secure'}
            </span>
          </div>
        </div>
      </div>

      {/* Total Sessions */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-600">Total Sessions</p>
            <p className="text-3xl font-bold text-blue-600">{stats.total_connections.toLocaleString()}</p>
          </div>
          <div className="bg-blue-100 p-3 rounded-lg">
            <Shield className="w-6 h-6 text-blue-600" />
          </div>
        </div>
        <div className="mt-4">
          <div className="flex items-center space-x-2">
            <Activity className="w-3 h-3 text-green-500" />
            <span className="text-sm text-gray-600">All time connections</span>
          </div>
        </div>
      </div>

      {/* Commands Executed */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-600">Commands</p>
            <p className="text-3xl font-bold text-purple-600">{stats.total_commands.toLocaleString()}</p>
          </div>
          <div className="bg-purple-100 p-3 rounded-lg">
            <Terminal className="w-6 h-6 text-purple-600" />
          </div>
        </div>
        <div className="mt-4">
          <div className="flex items-center space-x-2">
            <div className="w-3 h-3 bg-purple-400 rounded-full animate-pulse"></div>
            <span className="text-sm text-gray-600">Commands intercepted</span>
          </div>
        </div>
      </div>

      {/* File Accesses */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-600">File Access</p>
            <p className="text-3xl font-bold text-green-600">{stats.total_files.toLocaleString()}</p>
          </div>
          <div className="bg-green-100 p-3 rounded-lg">
            <FileText className="w-6 h-6 text-green-600" />
          </div>
        </div>
        <div className="mt-4">
          <div className="flex items-center space-x-2">
            <FileText className="w-3 h-3 text-green-500" />
            <span className="text-sm text-gray-600">Files accessed</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default StatsCards;