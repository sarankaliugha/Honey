import React, { useState, useEffect } from 'react';
import { 
  User, MapPin, Clock, Terminal, AlertTriangle, 
  Activity, ChevronRight, Monitor, Globe, Wifi
} from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import type { Socket } from 'socket.io-client';

interface AttackerSession {
  session_id: string;
  ip_address: string;
  username: string;
  start_time: string;
  commands_count: number;
  last_activity: string;
  status: string;
}

interface Command {
  id: string;
  command: string;
  timestamp: string;
}

interface AttackerPanelProps {
  session: AttackerSession;
  socket: Socket | null;
}

const AttackerPanel: React.FC<AttackerPanelProps> = ({ session, socket }) => {
  const [commands, setCommands] = useState<Command[]>([]);
  const [isExpanded, setIsExpanded] = useState(false);
  const [lastCommandTime, setLastCommandTime] = useState<string>('');

  useEffect(() => {
    // Load initial commands for this session
    loadCommands();
    
    // Listen for new commands for this specific session
    if (socket) {
      const handleNewCommand = (data: any) => {
        if (data.session_id === session.session_id) {
          const newCommand = {
            id: Date.now().toString(),
            command: data.command,
            timestamp: data.timestamp
          };
          setCommands(prev => [...prev, newCommand]);
          setLastCommandTime(data.timestamp);
        }
      };

      socket.on('new_command', handleNewCommand);
      
      return () => {
        socket.off('new_command', handleNewCommand);
      };
    }
  }, [session.session_id, socket]);

  const loadCommands = async () => {
    try {
      const response = await fetch(`/api/commands/${session.session_id}`);
      if (response.ok) {
        const data = await response.json();
        setCommands(data.commands || []);
        if (data.commands && data.commands.length > 0) {
          setLastCommandTime(data.commands[data.commands.length - 1].timestamp);
        }
      }
    } catch (error) {
      console.error('Error loading commands:', error);
    }
  };

  const getCountryFlag = (ip: string) => {
    // Simple IP to country mapping for demo
    const ipToCountry: { [key: string]: string } = {
      '192.168.1.100': '🇺🇸',
      '10.0.0.50': '🇨🇳',
      '172.16.0.25': '🇷🇺',
      '203.0.113.10': '🇩🇪',
      '198.51.100.20': '🇬🇧',
      '93.184.216.34': '🇫🇷',
    };
    return ipToCountry[ip] || '🌍';
  };

  const getRiskLevel = () => {
    if (session.commands_count > 20) return { level: 'Critical', color: 'red', bg: 'red' };
    if (session.commands_count > 10) return { level: 'High', color: 'orange', bg: 'orange' };
    if (session.commands_count > 5) return { level: 'Medium', color: 'yellow', bg: 'yellow' };
    return { level: 'Low', color: 'green', bg: 'green' };
  };

  const risk = getRiskLevel();
  const startTime = new Date(session.start_time);
  const sessionDuration = formatDistanceToNow(startTime, { addSuffix: false });

  return (
    <div className="bg-white border border-red-200 rounded-xl shadow-sm hover:shadow-md transition-all duration-200">
      {/* Header */}
      <div className="p-6 border-b border-gray-100">
        <div className="flex items-start justify-between">
          <div className="flex items-center space-x-3">
            <div className="bg-red-100 p-2 rounded-lg">
              <User className="w-5 h-5 text-red-600" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="font-semibold text-gray-900">{session.username}</h3>
                <span className="text-xl">{getCountryFlag(session.ip_address)}</span>
              </div>
              <div className="flex items-center space-x-1 text-sm text-gray-600 mt-1">
                <Globe className="w-3 h-3" />
                <span>{session.ip_address}</span>
              </div>
            </div>
          </div>
          
          <div className={`px-3 py-1 rounded-full text-xs font-medium bg-${risk.bg}-100 text-${risk.color}-800`}>
            {risk.level} Risk
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="p-6">
        <div className="grid grid-cols-2 gap-4 mb-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900">{session.commands_count}</div>
            <div className="text-sm text-gray-600">Commands</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900">{sessionDuration}</div>
            <div className="text-sm text-gray-600">Duration</div>
          </div>
        </div>

        {/* Activity indicators */}
        <div className="space-y-3">
          <div className="flex items-center justify-between text-sm">
            <div className="flex items-center space-x-2">
              <Clock className="w-4 h-4 text-gray-400" />
              <span className="text-gray-600">Session started</span>
            </div>
            <span className="text-gray-900">{formatDistanceToNow(startTime)} ago</span>
          </div>
          
          {lastCommandTime && (
            <div className="flex items-center justify-between text-sm">
              <div className="flex items-center space-x-2">
                <Activity className="w-4 h-4 text-gray-400" />
                <span className="text-gray-600">Last activity</span>
              </div>
              <span className="text-gray-900">
                {formatDistanceToNow(new Date(lastCommandTime))} ago
              </span>
            </div>
          )}

          <div className="flex items-center justify-between text-sm">
            <div className="flex items-center space-x-2">
              <Wifi className="w-4 h-4 text-gray-400" />
              <span className="text-gray-600">Connection status</span>
            </div>
            <div className="flex items-center space-x-2">
              <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
              <span className="text-green-700 font-medium">Active</span>
            </div>
          </div>
        </div>

        {/* Expand button */}
        <button
          onClick={() => setIsExpanded(!isExpanded)}
          className="w-full mt-4 flex items-center justify-center space-x-2 py-2 px-4 bg-gray-50 hover:bg-gray-100 rounded-lg transition-colors duration-200 text-sm font-medium text-gray-700"
        >
          <Terminal className="w-4 h-4" />
          <span>{isExpanded ? 'Hide' : 'Show'} Commands</span>
          <ChevronRight className={`w-4 h-4 transition-transform ${isExpanded ? 'rotate-90' : ''}`} />
        </button>
      </div>

      {/* Command History */}
      {isExpanded && (
        <div className="border-t border-gray-100">
          <div className="p-4">
            <h4 className="text-sm font-medium text-gray-900 mb-3 flex items-center space-x-2">
              <Terminal className="w-4 h-4" />
              <span>Command History</span>
            </h4>
            
            <div className="bg-gray-900 rounded-lg p-4 max-h-64 overflow-y-auto">
              {commands.length === 0 ? (
                <p className="text-gray-400 text-sm">No commands executed yet...</p>
              ) : (
                <div className="space-y-2">
                  {commands.slice(-10).map((command) => (
                    <div key={command.id} className="text-sm">
                      <div className="text-gray-400 text-xs mb-1">
                        {new Date(command.timestamp).toLocaleTimeString()}
                      </div>
                      <div className="text-green-400 font-mono">
                        $ {command.command}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            
            {commands.length > 10 && (
              <p className="text-xs text-gray-500 mt-2 text-center">
                Showing last 10 commands ({commands.length} total)
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default AttackerPanel;