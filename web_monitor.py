from flask import Flask, jsonify, render_template, request, send_from_directory
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_cors import CORS
import threading
import time
from datetime import datetime, timedelta
from database import DatabaseManager
from honeypot import FakeSSHHoneypot
import json

# --- Static assets (built React app) auto-detection ---
from pathlib import Path as _Path
_PROJECT_DIR = _Path(__file__).resolve().parent
_DIST_CANDIDATES = [_PROJECT_DIR / "dist", _PROJECT_DIR / "ui" / "dist"]
_STATIC_DIR = next((str(p) for p in _DIST_CANDIDATES if p.exists()), None)
if _STATIC_DIR:
    app = Flask(__name__, static_folder=_STATIC_DIR, static_url_path="")
else:
    app = Flask(__name__)
app.config['SECRET_KEY'] = 'honeypot_secret_key_2024'
socketio = SocketIO(app, cors_allowed_origins='*', async_mode='threading')
CORS(app)

# Global instances
db = DatabaseManager()
honeypot_instance = None
active_monitoring = {}

class MonitoringManager:
    def __init__(self):
        self.max_sessions = 3
        self.active_sessions = {}
        self.monitoring_clients = set()
    
    def add_session(self, session_data):
        """Add new session for monitoring"""
        if len(self.active_sessions) < self.max_sessions:
            session_id = session_data['session_id']
            self.active_sessions[session_id] = session_data
            self.broadcast_session_update()
            return True
        return False
    
    def remove_session(self, session_id):
        """Remove session from monitoring"""
        if session_id in self.active_sessions:
            del self.active_sessions[session_id]
            self.broadcast_session_update()
    
    def broadcast_session_update(self):
        """Broadcast session updates to all connected clients"""
        socketio.emit('session_update', {
            'active_sessions': list(self.active_sessions.values()),
            'count': len(self.active_sessions)
        })
    
    def get_session_stats(self):
        """Get current session statistics"""
        return {
            'active_count': len(self.active_sessions),
            'max_sessions': self.max_sessions,
            'sessions': list(self.active_sessions.values())
        }

monitor_manager = MonitoringManager()

@app.route('/api/health')
def health_check():
    """API health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'database': 'connected' if db.get_connection() else 'disconnected'
    })

@app.route('/api/stats')
def get_stats():
    """Get current honeypot statistics"""
    try:
        # Get database stats
        total_connections = db.get_total_connections()
        total_commands = db.get_total_commands()
        total_files = db.get_total_file_accesses()
        recent_attacks = db.get_recent_connections(limit=10)
        
        # Get active session stats
        session_stats = monitor_manager.get_session_stats()
        
        return jsonify({
            'total_connections': total_connections,
            'total_commands': total_commands,
            'total_files': total_files,
            'active_sessions': session_stats,
            'recent_attacks': recent_attacks
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/connections')
def get_connections():
    """Get connection history with pagination"""
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 50))
        
        connections = db.get_connections_paginated(page, limit)
        total = db.get_total_connections()
        
        return jsonify({
            'connections': connections,
            'total': total,
            'page': page,
            'limit': limit,
            'pages': (total + limit - 1) // limit
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/commands/<session_id>')
def get_session_commands(session_id):
    """Get commands for specific session"""
    try:
        commands = db.get_commands_by_session(session_id)
        return jsonify({'commands': commands})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/files')
def get_files():
    """Get file access history"""
    try:
        files = db.get_all_file_accesses()
        return jsonify({'files': files})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/top-ips')
def get_top_ips():
    """Get top attacking IP addresses"""
    try:
        top_ips = db.get_top_attacking_ips(limit=10)
        return jsonify({'top_ips': top_ips})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/attack-timeline')
def get_attack_timeline():
    """Get attack timeline for charts"""
    try:
        days = int(request.args.get('days', 7))
        timeline = db.get_attack_timeline(days)
        return jsonify({'timeline': timeline})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# WebSocket events
@socketio.on('connect')
def handle_connect():
    """Handle client connection to WebSocket"""
    print(f"Client connected: {request.sid}")
    join_room('monitoring')
    
    # Send current session stats
    emit('session_update', {
        'active_sessions': list(monitor_manager.active_sessions.values()),
        'count': len(monitor_manager.active_sessions)
    })

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print(f"Client disconnected: {request.sid}")
    leave_room('monitoring')

@socketio.on('join_monitoring')
def handle_join_monitoring():
    """Client wants to start monitoring"""
    join_room('monitoring')
    monitor_manager.monitoring_clients.add(request.sid)
    
    # Send current active sessions
    emit('session_update', {
        'active_sessions': list(monitor_manager.active_sessions.values()),
        'count': len(monitor_manager.active_sessions)
    })

@socketio.on('leave_monitoring')
def handle_leave_monitoring():
    """Client wants to stop monitoring"""
    leave_room('monitoring')
    monitor_manager.monitoring_clients.discard(request.sid)

def simulate_attacker_activity():
    """Simulate attacker activity for demonstration"""
    import random
    import uuid
    
    fake_ips = [
        '192.168.1.100', '10.0.0.50', '172.16.0.25',
        '203.0.113.10', '198.51.100.20', '93.184.216.34'
    ]
    
    fake_usernames = ['admin', 'root', 'user', 'guest', 'test', 'administrator']
    fake_commands = [
        'ls -la', 'pwd', 'whoami', 'cat /etc/passwd', 'ps aux',
        'netstat -an', 'uname -a', 'id', 'ifconfig', 'top'
    ]
    
    while True:
        try:
            # Randomly add/remove sessions to simulate activity
            if len(monitor_manager.active_sessions) < 3 and random.random() > 0.7:
                session_id = str(uuid.uuid4())
                session_data = {
                    'session_id': session_id,
                    'ip_address': random.choice(fake_ips),
                    'username': random.choice(fake_usernames),
                    'start_time': datetime.now().isoformat(),
                    'commands_count': 0,
                    'last_activity': datetime.now().isoformat(),
                    'status': 'active'
                }
                
                monitor_manager.add_session(session_data)
                
                # Log to database
                db.log_connection(session_id, session_data['ip_address'], session_data['username'])
            
            # Simulate commands for active sessions
            for session_id, session in list(monitor_manager.active_sessions.items()):
                if random.random() > 0.8:  # 20% chance of command
                    command = random.choice(fake_commands)
                    db.log_command(session_id, command)
                    
                    # Update session
                    session['commands_count'] += 1
                    session['last_activity'] = datetime.now().isoformat()
                    
                    # Emit command event
                    socketio.emit('new_command', {
                        'session_id': session_id,
                        'command': command,
                        'timestamp': datetime.now().isoformat()
                    }, room='monitoring')
                
                # Randomly end sessions
                if random.random() > 0.95:  # 5% chance to end
                    monitor_manager.remove_session(session_id)
                    db.end_connection(session_id)
                    
                    socketio.emit('session_ended', {
                        'session_id': session_id
                    }, room='monitoring')
            
            time.sleep(2)  # Check every 2 seconds
            
        except Exception as e:
            print(f"Simulation error: {e}")
            time.sleep(5)

def start_background_tasks():
    """Start background monitoring tasks"""
    # Start activity simulation in a separate thread
    simulation_thread = threading.Thread(target=simulate_attacker_activity)
    simulation_thread.daemon = True
    simulation_thread.start()
    
    print("📊 Background monitoring tasks started")

# --- Serve built dashboard if available ---
if _STATIC_DIR:
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_index(path):
        from os.path import join, exists
        target = join(_STATIC_DIR, path) if path else join(_STATIC_DIR, 'index.html')
        if path and exists(target):
            return send_from_directory(_STATIC_DIR, path)
        return send_from_directory(_STATIC_DIR, 'index.html')


if __name__ == '__main__':
    # Initialize database
    db.init_db()
    start_background_tasks()
    print("🌐 Starting Flask-SocketIO server...")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)
