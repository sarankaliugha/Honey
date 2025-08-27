import React, { useState, useEffect } from 'react';
import { Shield, Activity, Database, Users, AlertTriangle, Clock } from 'lucide-react';
import Navbar from './components/Navbar';
import AttackerPanel from './components/AttackerPanel';
import HistoryPanel from './components/HistoryPanel';
import StatsCards from './components/StatsCards';
import { io, Socket } from 'socket.io-client';

interface AttackerSession {
  session_id: string;
  ip_address: string;
  username: string;
  start_time: string;
  commands_count: number;
  last_activity: string;
  status: string;
}

interface Stats {
  total_connections: number;
  total_commands: number;
  total_files: number;
  active_sessions: {
    active_count: number;
    max_sessions: number;
    sessions: AttackerSession[];
  };
  recent_attacks: any[];
}

function App() {
  const [activeTab, setActiveTab] = useState<'live' | 'history'>('live');
  const [activeSessions, setActiveSessions] = useState<AttackerSession[]>([]);
  const [stats, setStats] = useState<Stats>({
    total_connections: 0,
    total_commands: 0,
    total_files: 0,
    active_sessions: { active_count: 0, max_sessions: 3, sessions: [] },
    recent_attacks: []
  });
  const [socket, setSocket] = useState<Socket | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [lastUpdate, setLastUpdate] = useState<string>('Never');

  useEffect(() => {
    // Initialize socket connection
    const newSocket = io('http://localhost:5000', {
      transports: ['websocket', 'polling'],
    });

    newSocket.on('connect', () => {
      console.log('Connected to server');
      setIsConnected(true);
      newSocket.emit('join_monitoring');
    });

    newSocket.on('disconnect', () => {
      console.log('Disconnected from server');
      setIsConnected(false);
    });

    newSocket.on('session_update', (data) => {
      setActiveSessions(data.active_sessions || []);
      setLastUpdate(new Date().toLocaleTimeString());
    });

    newSocket.on('new_command', (data) => {
      console.log('New command:', data);
      // Update the specific session's command count
      setActiveSessions(prev => 
        prev.map(session => 
          session.session_id === data.session_id
            ? { ...session, commands_count: session.commands_count + 1, last_activity: data.timestamp }
            : session
        )
      );
      setLastUpdate(new Date().toLocaleTimeString());
    });

    newSocket.on('session_ended', (data) => {
      console.log('Session ended:', data);
      setActiveSessions(prev => 
        prev.filter(session => session.session_id !== data.session_id)
      );
      setLastUpdate(new Date().toLocaleTimeString());
    });

    setSocket(newSocket);

    // Load initial stats
    loadStats();

    // Set up polling for stats
    const statsInterval = setInterval(loadStats, 10000);

    return () => {
      newSocket.close();
      clearInterval(statsInterval);
    };
  }, []);

  const loadStats = async () => {
    try {
      const response = await fetch('/api/stats');
      if (response.ok) {
        const data = await response.json();
        setStats(data);
      }
    } catch (error) {
      console.error('Error loading stats:', error);
    }
  };

  const getConnectionStatus = () => {
    if (isConnected) {
      return { status: 'Connected', color: 'text-green-600', icon: Activity };
    }
    return { status: 'Disconnected', color: 'text-red-600', icon: AlertTriangle };
  };

  const connectionStatus = getConnectionStatus();

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      <Navbar />
      
      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <div className="bg-gradient-to-r from-amber-500 to-orange-600 p-3 rounded-xl shadow-lg">
                <Shield className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-700 bg-clip-text text-transparent">
                  Honeypot Monitor
                </h1>
                <p className="text-gray-600 mt-1">Real-time SSH intrusion detection system</p>
              </div>
            </div>
            
            <div className="flex items-center space-x-6">
              <div className="flex items-center space-x-2 text-sm">
                <connectionStatus.icon className={`w-4 h-4 ${connectionStatus.color}`} />
                <span className={connectionStatus.color}>{connectionStatus.status}</span>
              </div>
              <div className="flex items-center space-x-2 text-sm text-gray-600">
                <Clock className="w-4 h-4" />
                <span>Last update: {lastUpdate}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <StatsCards stats={stats} activeSessions={activeSessions} />
      </div>

      {/* Tab Navigation */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="bg-white rounded-xl shadow-sm border">
          <div className="border-b border-gray-200">
            <nav className="-mb-px flex space-x-8 px-6">
              <button
                onClick={() => setActiveTab('live')}
                className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors duration-200 ${
                  activeTab === 'live'
                    ? 'border-amber-500 text-amber-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <div className="flex items-center space-x-2">
                  <Activity className="w-4 h-4" />
                  <span>Live Monitoring</span>
                  {activeSessions.length > 0 && (
                    <span className="bg-red-100 text-red-800 text-xs px-2 py-1 rounded-full">
                      {activeSessions.length}
                    </span>
                  )}
                </div>
              </button>
              <button
                onClick={() => setActiveTab('history')}
                className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors duration-200 ${
                  activeTab === 'history'
                    ? 'border-amber-500 text-amber-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <div className="flex items-center space-x-2">
                  <Database className="w-4 h-4" />
                  <span>History</span>
                </div>
              </button>
            </nav>
          </div>

          {/* Tab Content */}
          <div className="p-6">
            {activeTab === 'live' ? (
              <div>
                {activeSessions.length === 0 ? (
                  <div className="text-center py-12">
                    <Shield className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                    <h3 className="text-lg font-medium text-gray-900 mb-2">No Active Threats</h3>
                    <p className="text-gray-600 max-w-sm mx-auto">
                      Your honeypot is running and waiting for attackers to connect. 
                      Active sessions will appear here in real-time.
                    </p>
                    <div className="mt-6 flex items-center justify-center space-x-2 text-sm text-gray-500">
                      <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
                      <span>Monitoring active</span>
                    </div>
                  </div>
                ) : (
                  <div>
                    <div className="mb-6">
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        Active Attacker Sessions ({activeSessions.length}/3)
                      </h3>
                      <p className="text-gray-600">
                        Real-time monitoring of ongoing intrusion attempts
                      </p>
                    </div>
                    
                    <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
                      {activeSessions.map((session) => (
                        <AttackerPanel
                          key={session.session_id}
                          session={session}
                          socket={socket}
                        />
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <HistoryPanel stats={stats} />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;