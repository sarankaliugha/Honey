import React, { useState, useEffect } from 'react';
import { 
  Database, Download, Search, Calendar, Filter, 
  Globe, User, Terminal, FileText, Clock, TrendingUp
} from 'lucide-react';
import { formatDistanceToNow, format } from 'date-fns';

interface Connection {
  session_id: string;
  ip_address: string;
  username: string;
  start_time: string;
  end_time: string;
  duration: number;
  commands_count: number;
  status: string;
}

interface FileAccess {
  id: number;
  session_id: string;
  filename: string;
  file_size: number;
  access_type: string;
  timestamp: string;
  ip_address: string;
  username: string;
}

interface HistoryPanelProps {
  stats: any;
}

const HistoryPanel: React.FC<HistoryPanelProps> = ({ stats }) => {
  const [activeHistoryTab, setActiveHistoryTab] = useState<'connections' | 'commands' | 'files'>('connections');
  const [connections, setConnections] = useState<Connection[]>([]);
  const [fileAccesses, setFileAccesses] = useState<FileAccess[]>([]);
  const [topIPs, setTopIPs] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  useEffect(() => {
    if (activeHistoryTab === 'connections') {
      loadConnections();
    } else if (activeHistoryTab === 'files') {
      loadFileAccesses();
    }
    loadTopIPs();
  }, [activeHistoryTab, currentPage]);

  const loadConnections = async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/connections?page=${currentPage}&limit=20`);
      if (response.ok) {
        const data = await response.json();
        setConnections(data.connections || []);
        setTotalPages(data.pages || 1);
      }
    } catch (error) {
      console.error('Error loading connections:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadFileAccesses = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/files');
      if (response.ok) {
        const data = await response.json();
        setFileAccesses(data.files || []);
      }
    } catch (error) {
      console.error('Error loading file accesses:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadTopIPs = async () => {
    try {
      const response = await fetch('/api/top-ips');
      if (response.ok) {
        const data = await response.json();
        setTopIPs(data.top_ips || []);
      }
    } catch (error) {
      console.error('Error loading top IPs:', error);
    }
  };

  const formatDuration = (seconds: number) => {
    if (!seconds) return 'N/A';
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    
    if (hours > 0) {
      return `${hours}h ${minutes}m ${secs}s`;
    } else if (minutes > 0) {
      return `${minutes}m ${secs}s`;
    }
    return `${secs}s`;
  };

  const getStatusBadge = (status: string) => {
    const statusStyles: { [key: string]: string } = {
      active: 'bg-green-100 text-green-800',
      ended: 'bg-gray-100 text-gray-800',
    };
    
    return (
      <span className={`px-2 py-1 text-xs font-medium rounded-full ${statusStyles[status] || 'bg-gray-100 text-gray-800'}`}>
        {status}
      </span>
    );
  };

  const getRiskColor = (commandCount: number) => {
    if (commandCount > 20) return 'text-red-600';
    if (commandCount > 10) return 'text-orange-600';
    if (commandCount > 5) return 'text-yellow-600';
    return 'text-green-600';
  };

  const filteredConnections = connections.filter(conn =>
    conn.ip_address.includes(searchTerm) ||
    conn.username.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const filteredFiles = fileAccesses.filter(file =>
    file.filename.toLowerCase().includes(searchTerm.toLowerCase()) ||
    file.ip_address.includes(searchTerm) ||
    file.username.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Top Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-gradient-to-r from-blue-500 to-blue-600 p-4 rounded-xl text-white">
          <div className="flex items-center space-x-3">
            <Database className="w-8 h-8 opacity-80" />
            <div>
              <p className="text-blue-100 text-sm">Total Sessions</p>
              <p className="text-2xl font-bold">{stats.total_connections}</p>
            </div>
          </div>
        </div>
        
        <div className="bg-gradient-to-r from-purple-500 to-purple-600 p-4 rounded-xl text-white">
          <div className="flex items-center space-x-3">
            <Terminal className="w-8 h-8 opacity-80" />
            <div>
              <p className="text-purple-100 text-sm">Commands Executed</p>
              <p className="text-2xl font-bold">{stats.total_commands}</p>
            </div>
          </div>
        </div>
        
        <div className="bg-gradient-to-r from-green-500 to-green-600 p-4 rounded-xl text-white">
          <div className="flex items-center space-x-3">
            <FileText className="w-8 h-8 opacity-80" />
            <div>
              <p className="text-green-100 text-sm">File Accesses</p>
              <p className="text-2xl font-bold">{stats.total_files}</p>
            </div>
          </div>
        </div>
        
        <div className="bg-gradient-to-r from-red-500 to-red-600 p-4 rounded-xl text-white">
          <div className="flex items-center space-x-3">
            <TrendingUp className="w-8 h-8 opacity-80" />
            <div>
              <p className="text-red-100 text-sm">Unique IPs</p>
              <p className="text-2xl font-bold">{topIPs.length}</p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Content Area */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-xl border shadow-sm">
            {/* Tab Navigation */}
            <div className="border-b border-gray-200">
              <nav className="-mb-px flex space-x-8 px-6">
                <button
                  onClick={() => setActiveHistoryTab('connections')}
                  className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                    activeHistoryTab === 'connections'
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  <div className="flex items-center space-x-2">
                    <Globe className="w-4 h-4" />
                    <span>Connections</span>
                  </div>
                </button>
                <button
                  onClick={() => setActiveHistoryTab('files')}
                  className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                    activeHistoryTab === 'files'
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  <div className="flex items-center space-x-2">
                    <FileText className="w-4 h-4" />
                    <span>File Access</span>
                  </div>
                </button>
              </nav>
            </div>

            {/* Search and Filters */}
            <div className="p-6 border-b border-gray-100">
              <div className="flex items-center space-x-4">
                <div className="flex-1 relative">
                  <Search className="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
                  <input
                    type="text"
                    placeholder="Search by IP, username, or filename..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
                <button className="flex items-center space-x-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors">
                  <Filter className="w-4 h-4" />
                  <span>Filter</span>
                </button>
                <button className="flex items-center space-x-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors">
                  <Download className="w-4 h-4" />
                  <span>Export</span>
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="p-6">
              {loading ? (
                <div className="text-center py-8">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                  <p className="text-gray-600 mt-2">Loading...</p>
                </div>
              ) : (
                <>
                  {activeHistoryTab === 'connections' && (
                    <div className="overflow-x-auto">
                      <table className="w-full">
                        <thead>
                          <tr className="border-b border-gray-200">
                            <th className="text-left py-3 px-4 font-medium text-gray-600">IP Address</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">Username</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">Duration</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">Commands</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">Started</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredConnections.map((connection) => (
                            <tr key={connection.session_id} className="border-b border-gray-100 hover:bg-gray-50">
                              <td className="py-3 px-4 font-mono text-sm">{connection.ip_address}</td>
                              <td className="py-3 px-4">{connection.username}</td>
                              <td className="py-3 px-4 text-sm">{formatDuration(connection.duration)}</td>
                              <td className={`py-3 px-4 font-semibold ${getRiskColor(connection.commands_count)}`}>
                                {connection.commands_count}
                              </td>
                              <td className="py-3 px-4 text-sm text-gray-600">
                                {format(new Date(connection.start_time), 'MMM dd, HH:mm')}
                              </td>
                              <td className="py-3 px-4">{getStatusBadge(connection.status)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      
                      {filteredConnections.length === 0 && (
                        <div className="text-center py-8">
                          <p className="text-gray-600">No connections found</p>
                        </div>
                      )}
                    </div>
                  )}

                  {activeHistoryTab === 'files' && (
                    <div className="overflow-x-auto">
                      <table className="w-full">
                        <thead>
                          <tr className="border-b border-gray-200">
                            <th className="text-left py-3 px-4 font-medium text-gray-600">Filename</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">Access Type</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">Size</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">IP Address</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">User</th>
                            <th className="text-left py-3 px-4 font-medium text-gray-600">Time</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredFiles.map((file) => (
                            <tr key={file.id} className="border-b border-gray-100 hover:bg-gray-50">
                              <td className="py-3 px-4 font-mono text-sm">{file.filename}</td>
                              <td className="py-3 px-4">
                                <span className={`px-2 py-1 text-xs rounded-full ${
                                  file.access_type === 'read' ? 'bg-blue-100 text-blue-800' :
                                  file.access_type === 'write' ? 'bg-orange-100 text-orange-800' :
                                  file.access_type === 'execute' ? 'bg-red-100 text-red-800' :
                                  'bg-gray-100 text-gray-800'
                                }`}>
                                  {file.access_type}
                                </span>
                              </td>
                              <td className="py-3 px-4 text-sm">{file.file_size} bytes</td>
                              <td className="py-3 px-4 font-mono text-sm">{file.ip_address}</td>
                              <td className="py-3 px-4">{file.username}</td>
                              <td className="py-3 px-4 text-sm text-gray-600">
                                {formatDistanceToNow(new Date(file.timestamp))} ago
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      
                      {filteredFiles.length === 0 && (
                        <div className="text-center py-8">
                          <p className="text-gray-600">No file accesses found</p>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Pagination */}
                  {activeHistoryTab === 'connections' && totalPages > 1 && (
                    <div className="flex justify-center mt-6">
                      <div className="flex space-x-2">
                        {Array.from({ length: totalPages }, (_, i) => (
                          <button
                            key={i + 1}
                            onClick={() => setCurrentPage(i + 1)}
                            className={`px-3 py-1 rounded-md text-sm ${
                              currentPage === i + 1
                                ? 'bg-blue-600 text-white'
                                : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                            }`}
                          >
                            {i + 1}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </div>

        {/* Sidebar - Top Attacking IPs */}
        <div className="lg:col-span-1">
          <div className="bg-white rounded-xl border shadow-sm">
            <div className="p-6 border-b border-gray-100">
              <h3 className="text-lg font-semibold text-gray-900 flex items-center space-x-2">
                <Globe className="w-5 h-5" />
                <span>Top Attacking IPs</span>
              </h3>
            </div>
            
            <div className="p-6">
              <div className="space-y-4">
                {topIPs.slice(0, 10).map((ip, index) => (
                  <div key={ip.ip_address} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className="text-xs font-medium text-gray-500">#{index + 1}</span>
                        <span className="font-mono text-sm">{ip.ip_address}</span>
                      </div>
                      <div className="text-xs text-gray-600 mt-1">
                        {ip.unique_usernames} users, last seen {formatDistanceToNow(new Date(ip.last_seen))} ago
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-lg font-bold text-red-600">{ip.connection_count}</div>
                      <div className="text-xs text-gray-500">attempts</div>
                    </div>
                  </div>
                ))}
              </div>
              
              {topIPs.length === 0 && (
                <div className="text-center py-8">
                  <p className="text-gray-600">No attack data available</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default HistoryPanel;