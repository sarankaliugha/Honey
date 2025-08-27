import sqlite3
import os
import threading
from datetime import datetime, timedelta
from contextlib import contextmanager
import logging

class DatabaseManager:
    def __init__(self, db_path="honeypot.db"):
        self.db_path = db_path
        self.local = threading.local()
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging for database operations"""
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    @contextmanager
    def get_connection(self):
        """Get thread-local database connection"""
        if not hasattr(self.local, 'connection') or self.local.connection is None:
            self.local.connection = sqlite3.connect(
                self.db_path, 
                check_same_thread=False,
                timeout=20.0
            )
            self.local.connection.row_factory = sqlite3.Row
        
        try:
            yield self.local.connection
        except Exception as e:
            self.local.connection.rollback()
            self.logger.error(f"Database error: {e}")
            raise
        else:
            self.local.connection.commit()
    
    def init_db(self):
        """Initialize database with schema from models.sql"""
        try:
            if os.path.exists('models.sql'):
                with open('models.sql', 'r') as f:
                    schema_sql = f.read()
            else:
                # Fallback schema if models.sql doesn't exist
                schema_sql = self.get_default_schema()
            
            with self.get_connection() as conn:
                conn.executescript(schema_sql)
                self.logger.info("Database initialized successfully")
                print("✅ Database initialized")
                
        except Exception as e:
            self.logger.error(f"Database initialization error: {e}")
            print(f"❌ Database initialization failed: {e}")
    
    def get_default_schema(self):
        """Return default database schema"""
        return '''
        CREATE TABLE IF NOT EXISTS connections (
            session_id TEXT PRIMARY KEY,
            ip_address TEXT NOT NULL,
            username TEXT NOT NULL,
            start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            end_time TIMESTAMP NULL,
            duration INTEGER NULL,
            commands_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active'
        );
        
        CREATE TABLE IF NOT EXISTS commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            command TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            response_length INTEGER DEFAULT 0,
            FOREIGN KEY (session_id) REFERENCES connections (session_id)
        );
        
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            file_content BLOB,
            file_size INTEGER DEFAULT 0,
            access_type TEXT DEFAULT 'read',
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES connections (session_id)
        );
        
        CREATE INDEX IF NOT EXISTS idx_connections_ip ON connections(ip_address);
        CREATE INDEX IF NOT EXISTS idx_connections_time ON connections(start_time);
        CREATE INDEX IF NOT EXISTS idx_commands_session ON commands(session_id);
        CREATE INDEX IF NOT EXISTS idx_commands_time ON commands(timestamp);
        CREATE INDEX IF NOT EXISTS idx_files_session ON files(session_id);
        '''
    
    def log_connection(self, session_id, ip_address, username):
        """Log new connection"""
        try:
            with self.get_connection() as conn:
                conn.execute('''
                    INSERT INTO connections (session_id, ip_address, username, start_time, status)
                    VALUES (?, ?, ?, ?, 'active')
                ''', (session_id, ip_address, username, datetime.now()))
                
                self.logger.info(f"Connection logged: {session_id} from {ip_address}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error logging connection: {e}")
            return False
    
    def end_connection(self, session_id):
        """End connection and update statistics"""
        try:
            with self.get_connection() as conn:
                # Get start time and commands count
                cursor = conn.execute('''
                    SELECT start_time, 
                           (SELECT COUNT(*) FROM commands WHERE session_id = ?) as cmd_count
                    FROM connections 
                    WHERE session_id = ?
                ''', (session_id, session_id))
                
                row = cursor.fetchone()
                if row:
                    start_time = datetime.fromisoformat(row['start_time'])
                    end_time = datetime.now()
                    duration = int((end_time - start_time).total_seconds())
                    
                    # Update connection record
                    conn.execute('''
                        UPDATE connections 
                        SET end_time = ?, duration = ?, commands_count = ?, status = 'ended'
                        WHERE session_id = ?
                    ''', (end_time, duration, row['cmd_count'], session_id))
                    
                    self.logger.info(f"Connection ended: {session_id}")
                    return True
                    
        except Exception as e:
            self.logger.error(f"Error ending connection: {e}")
            return False
    
    def log_command(self, session_id, command, response_length=0):
        """Log command executed in session"""
        try:
            with self.get_connection() as conn:
                conn.execute('''
                    INSERT INTO commands (session_id, command, timestamp, response_length)
                    VALUES (?, ?, ?, ?)
                ''', (session_id, command, datetime.now(), response_length))
                
                return True
                
        except Exception as e:
            self.logger.error(f"Error logging command: {e}")
            return False
    
    def log_file_access(self, session_id, filename, file_content="", access_type="read"):
        """Log file access attempt"""
        try:
            with self.get_connection() as conn:
                file_size = len(file_content.encode()) if file_content else 0
                
                conn.execute('''
                    INSERT INTO files (session_id, filename, file_content, file_size, access_type, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (session_id, filename, file_content.encode(), file_size, access_type, datetime.now()))
                
                return True
                
        except Exception as e:
            self.logger.error(f"Error logging file access: {e}")
            return False
    
    def get_total_connections(self):
        """Get total number of connections"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('SELECT COUNT(*) as count FROM connections')
                return cursor.fetchone()['count']
        except:
            return 0
    
    def get_total_commands(self):
        """Get total number of commands"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('SELECT COUNT(*) as count FROM commands')
                return cursor.fetchone()['count']
        except:
            return 0
    
    def get_total_file_accesses(self):
        """Get total number of file accesses"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('SELECT COUNT(*) as count FROM files')
                return cursor.fetchone()['count']
        except:
            return 0
    
    def get_recent_connections(self, limit=10):
        """Get recent connections"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT session_id, ip_address, username, start_time, end_time, 
                           duration, commands_count, status
                    FROM connections 
                    ORDER BY start_time DESC 
                    LIMIT ?
                ''', (limit,))
                
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"Error getting recent connections: {e}")
            return []
    
    def get_connections_paginated(self, page=1, limit=50):
        """Get connections with pagination"""
        try:
            offset = (page - 1) * limit
            
            with self.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT session_id, ip_address, username, start_time, end_time, 
                           duration, commands_count, status
                    FROM connections 
                    ORDER BY start_time DESC 
                    LIMIT ? OFFSET ?
                ''', (limit, offset))
                
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"Error getting paginated connections: {e}")
            return []
    
    def get_commands_by_session(self, session_id):
        """Get all commands for specific session"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT id, command, timestamp, response_length
                    FROM commands 
                    WHERE session_id = ?
                    ORDER BY timestamp ASC
                ''', (session_id,))
                
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"Error getting session commands: {e}")
            return []
    
    def get_all_file_accesses(self):
        """Get all file access attempts"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT f.id, f.session_id, f.filename, f.file_size, 
                           f.access_type, f.timestamp, c.ip_address, c.username
                    FROM files f
                    JOIN connections c ON f.session_id = c.session_id
                    ORDER BY f.timestamp DESC
                    LIMIT 1000
                ''')
                
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"Error getting file accesses: {e}")
            return []
    
    def get_top_attacking_ips(self, limit=10):
        """Get top attacking IP addresses"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT ip_address, COUNT(*) as connection_count,
                           COUNT(DISTINCT username) as unique_usernames,
                           MAX(start_time) as last_seen
                    FROM connections 
                    GROUP BY ip_address 
                    ORDER BY connection_count DESC 
                    LIMIT ?
                ''', (limit,))
                
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"Error getting top IPs: {e}")
            return []
    
    def get_attack_timeline(self, days=7):
        """Get attack timeline for charts"""
        try:
            start_date = datetime.now() - timedelta(days=days)
            
            with self.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT DATE(start_time) as date, 
                           COUNT(*) as connections,
                           COUNT(DISTINCT ip_address) as unique_ips
                    FROM connections 
                    WHERE start_time >= ?
                    GROUP BY DATE(start_time)
                    ORDER BY date ASC
                ''', (start_date,))
                
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"Error getting attack timeline: {e}")
            return []
    
    def cleanup_old_data(self, days=30):
        """Clean up old data to prevent database bloat"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            with self.get_connection() as conn:
                # Delete old connections and related data
                cursor = conn.execute('''
                    DELETE FROM files 
                    WHERE session_id IN (
                        SELECT session_id FROM connections 
                        WHERE start_time < ?
                    )
                ''', (cutoff_date,))
                
                cursor = conn.execute('''
                    DELETE FROM commands 
                    WHERE session_id IN (
                        SELECT session_id FROM connections 
                        WHERE start_time < ?
                    )
                ''', (cutoff_date,))
                
                cursor = conn.execute('''
                    DELETE FROM connections 
                    WHERE start_time < ?
                ''', (cutoff_date,))
                
                self.logger.info(f"Cleaned up data older than {days} days")
                return True
                
        except Exception as e:
            self.logger.error(f"Error cleaning up data: {e}")
            return False