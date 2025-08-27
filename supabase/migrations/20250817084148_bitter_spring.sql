-- Honeypot Database Schema
-- Created: 2024
-- Description: SQLite schema for SSH honeypot monitoring system

-- Connections table - stores session information
CREATE TABLE IF NOT EXISTS connections (
    session_id TEXT PRIMARY KEY,
    ip_address TEXT NOT NULL,
    username TEXT NOT NULL,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP NULL,
    duration INTEGER NULL,
    commands_count INTEGER DEFAULT 0,
    status TEXT DEFAULT 'active',
    country TEXT NULL,
    user_agent TEXT NULL,
    notes TEXT NULL
);

-- Commands table - stores executed commands
CREATE TABLE IF NOT EXISTS commands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    command TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    response_length INTEGER DEFAULT 0,
    execution_time_ms INTEGER DEFAULT 0,
    success BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (session_id) REFERENCES connections (session_id) ON DELETE CASCADE
);

-- Files table - stores file access attempts and content
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    file_content BLOB,
    file_size INTEGER DEFAULT 0,
    access_type TEXT DEFAULT 'read', -- read, write, delete, execute
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    mime_type TEXT NULL,
    checksum TEXT NULL,
    FOREIGN KEY (session_id) REFERENCES connections (session_id) ON DELETE CASCADE
);

-- System events table - stores important system events
CREATE TABLE IF NOT EXISTS system_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL, -- login_attempt, file_upload, privilege_escalation, etc.
    session_id TEXT,
    description TEXT NOT NULL,
    severity TEXT DEFAULT 'info', -- info, warning, critical
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata TEXT, -- JSON string for additional data
    FOREIGN KEY (session_id) REFERENCES connections (session_id) ON DELETE SET NULL
);

-- Attack patterns table - stores detected attack patterns
CREATE TABLE IF NOT EXISTS attack_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pattern_name TEXT NOT NULL,
    pattern_regex TEXT NOT NULL,
    severity TEXT DEFAULT 'medium',
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- IP geolocation cache table - stores IP location data
CREATE TABLE IF NOT EXISTS ip_geolocation (
    ip_address TEXT PRIMARY KEY,
    country TEXT,
    country_code TEXT,
    region TEXT,
    city TEXT,
    latitude REAL,
    longitude REAL,
    isp TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Performance optimizing indexes
CREATE INDEX IF NOT EXISTS idx_connections_ip ON connections(ip_address);
CREATE INDEX IF NOT EXISTS idx_connections_start_time ON connections(start_time);
CREATE INDEX IF NOT EXISTS idx_connections_status ON connections(status);
CREATE INDEX IF NOT EXISTS idx_connections_username ON connections(username);

CREATE INDEX IF NOT EXISTS idx_commands_session_id ON commands(session_id);
CREATE INDEX IF NOT EXISTS idx_commands_timestamp ON commands(timestamp);
CREATE INDEX IF NOT EXISTS idx_commands_command ON commands(command);

CREATE INDEX IF NOT EXISTS idx_files_session_id ON files(session_id);
CREATE INDEX IF NOT EXISTS idx_files_timestamp ON files(timestamp);
CREATE INDEX IF NOT EXISTS idx_files_filename ON files(filename);
CREATE INDEX IF NOT EXISTS idx_files_access_type ON files(access_type);

CREATE INDEX IF NOT EXISTS idx_system_events_type ON system_events(event_type);
CREATE INDEX IF NOT EXISTS idx_system_events_timestamp ON system_events(timestamp);
CREATE INDEX IF NOT EXISTS idx_system_events_severity ON system_events(severity);

-- Views for common queries
CREATE VIEW IF NOT EXISTS active_sessions AS
SELECT 
    c.session_id,
    c.ip_address,
    c.username,
    c.start_time,
    c.commands_count,
    COUNT(cmd.id) as real_commands_count,
    MAX(cmd.timestamp) as last_command_time
FROM connections c
LEFT JOIN commands cmd ON c.session_id = cmd.session_id
WHERE c.status = 'active'
GROUP BY c.session_id, c.ip_address, c.username, c.start_time, c.commands_count;

CREATE VIEW IF NOT EXISTS session_summary AS
SELECT 
    c.session_id,
    c.ip_address,
    c.username,
    c.start_time,
    c.end_time,
    c.duration,
    COUNT(DISTINCT cmd.id) as total_commands,
    COUNT(DISTINCT f.id) as total_file_accesses,
    COUNT(DISTINCT se.id) as total_events
FROM connections c
LEFT JOIN commands cmd ON c.session_id = cmd.session_id
LEFT JOIN files f ON c.session_id = f.session_id
LEFT JOIN system_events se ON c.session_id = se.session_id
GROUP BY c.session_id;

-- Triggers for maintaining data consistency
CREATE TRIGGER IF NOT EXISTS update_commands_count
AFTER INSERT ON commands
BEGIN
    UPDATE connections 
    SET commands_count = commands_count + 1
    WHERE session_id = NEW.session_id;
END;

CREATE TRIGGER IF NOT EXISTS log_session_end
AFTER UPDATE OF status ON connections
WHEN NEW.status = 'ended' AND OLD.status = 'active'
BEGIN
    INSERT INTO system_events (event_type, session_id, description, severity)
    VALUES ('session_ended', NEW.session_id, 
            'Session ended: ' || NEW.username || '@' || NEW.ip_address, 'info');
END;

-- Insert default attack patterns
INSERT OR IGNORE INTO attack_patterns (pattern_name, pattern_regex, severity, description) VALUES
('SQL Injection Attempt', '.*(\bUNION\b|\bSELECT\b|\bINSERT\b|\bDELETE\b|\bUPDATE\b|\bDROP\b).*', 'high', 'Potential SQL injection attack'),
('Directory Traversal', '.*\.\./.*', 'medium', 'Directory traversal attempt'),
('System File Access', '.*(passwd|shadow|hosts|crontab).*', 'high', 'Attempt to access sensitive system files'),
('Network Reconnaissance', '.*(netstat|ifconfig|ip\s+addr|route).*', 'medium', 'Network reconnaissance activity'),
('Process Information', '.*(ps\s+aux|ps\s+-ef|top|htop).*', 'low', 'Process information gathering'),
('Download Attempt', '.*(wget|curl|fetch|download).*', 'high', 'Attempt to download external content'),
('Privilege Escalation', '.*(sudo|su\s+-|chmod|chown).*', 'critical', 'Privilege escalation attempt');

-- Create initial system event
INSERT OR IGNORE INTO system_events (event_type, description, severity) 
VALUES ('database_init', 'Honeypot database initialized', 'info');