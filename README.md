# 🍯 Honeypot SSH Intrusion Detection System

A comprehensive SSH honeypot and intrusion detection system with real-time monitoring capabilities. This project creates a fake SSH environment to capture and analyze unauthorized access attempts while providing a beautiful web dashboard for monitoring threats.

## 🚀 Features

### 🔒 Security Features
- **SSH Honeypot**: Fake SSH server that captures unauthorized access attempts
- **User Authentication**: Whitelist system for authorized users
- **Real SSH Redirect**: Authorized users are redirected to legitimate SSH server
- **Command Logging**: All attacker commands are captured and stored
- **File Access Monitoring**: Tracks file access attempts and content

### 📊 Monitoring Dashboard
- **Real-time Monitoring**: Live view of up to 3 active attacker sessions
- **Interactive Panels**: Detailed view of each attacker's activity
- **Historical Data**: Browse past attacks, commands, and file accesses
- **Statistics**: Comprehensive stats on attacks, IPs, and patterns
- **WebSocket Integration**: Real-time updates without page refresh

### 🎨 Modern UI
- **React + TypeScript**: Modern, responsive web interface
- **Tailwind CSS**: Beautiful, mobile-first design
- **Real-time Updates**: Socket.io for live data streaming
- **Interactive Charts**: Visual representation of attack data
- **Responsive Design**: Works perfectly on desktop and mobile

## 🏗️ Architecture

```
├── Backend (Python Flask + SocketIO)
│   ├── SSH Honeypot Server (Port 2222)
│   ├── SSH Redirect Server (Port 2223) 
│   ├── Web API Server (Port 5000)
│   └── SQLite Database
│
├── Frontend (React + Vite)
│   ├── Live Monitoring Dashboard
│   ├── Historical Data Viewer
│   └── Real-time Statistics
│
└── Database (SQLite)
    ├── connections (session data)
    ├── commands (executed commands)
    ├── files (file access attempts)
    └── system_events (security events)
```

## 🛠️ Installation

### Prerequisites
- Python 3.8+
- Node.js 16+
- npm or yarn

### Quick Start

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd honeypot-project
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Node.js dependencies:**
   ```bash
   cd ui
   npm install
   cd ..
   ```

4. **Initialize the database:**
   ```bash
   python seed_data.py
   ```

5. **Start the system:**
   ```bash
   chmod +x run.sh
   ./run.sh
   ```

6. **Access the dashboard:**
   - Web Dashboard: http://localhost:3000
   - API Endpoints: http://localhost:5000/api/

## 🎯 Usage

### Setting up Authorized Users

Edit `auth_users.json` to add legitimate users who should be redirected to the real SSH server:

```json
{
  "admin": "hashed_password",
  "user": "another_hashed_password"
}
```

Note: Passwords are stored as SHA-256 hashes. Use the auth module to add users safely.

### Connecting to the Honeypot

- **Unauthorized users**: Connect to port 2222 to enter the honeypot
- **Authorized users**: Connect to port 2223 for real SSH redirect

```bash
# This will enter the honeypot (fake environment)
ssh attacker@your-server -p 2222

# This will redirect to real SSH (for authorized users)
ssh admin@your-server -p 2223
```

### Monitoring Dashboard

The web dashboard provides:

1. **Live Tab**: Real-time monitoring of active attacker sessions
2. **History Tab**: Historical data analysis and search functionality
3. **Statistics**: Overall system metrics and threat intelligence

## 🗃️ Database Schema

### Connections Table
- `session_id`: Unique session identifier
- `ip_address`: Attacker's IP address
- `username`: Login attempt username
- `start_time`/`end_time`: Session duration
- `commands_count`: Number of commands executed
- `status`: Session status (active/ended)

### Commands Table
- `session_id`: Reference to connection
- `command`: Executed command
- `timestamp`: When command was executed
- `response_length`: Size of fake response

### Files Table
- `session_id`: Reference to connection
- `filename`: File path accessed
- `file_content`: Captured content (BLOB)
- `access_type`: read/write/execute/delete
- `timestamp`: When access occurred

## 🔧 Configuration

### Environment Variables
```bash
# Database
DATABASE_PATH=honeypot.db

# Server Ports
HONEYPOT_PORT=2222
REDIRECT_PORT=2223
WEB_PORT=5000
UI_PORT=3000

# Security
SECRET_KEY=your-secret-key-here

# SSH Redirect Target
REAL_SSH_HOST=localhost
REAL_SSH_PORT=22
```

### Customizing the Honeypot

Edit `honeypot.py` to customize:
- Fake command responses
- System information displayed
- File system simulation
- Banner messages

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
python -m pytest tests/

# Run specific test categories
python -m pytest tests/test_auth.py -v
python -m pytest tests/test_honeypot.py -v
python -m pytest tests/test_monitor.py -v
```

## 📚 API Documentation

### Core Endpoints

- `GET /api/health` - System health check
- `GET /api/stats` - Overall system statistics
- `GET /api/connections` - Connection history (paginated)
- `GET /api/commands/{session_id}` - Commands for session
- `GET /api/files` - File access history
- `GET /api/top-ips` - Top attacking IP addresses
- `GET /api/attack-timeline` - Attack frequency over time

### WebSocket Events

- `session_update` - New/ended sessions
- `new_command` - Real-time command execution
- `session_ended` - Session termination

## 🛡️ Security Considerations

### Production Deployment

1. **Change default credentials** in `auth_users.json`
2. **Use HTTPS** for the web dashboard
3. **Implement rate limiting** on API endpoints
4. **Regular database cleanup** to prevent disk space issues
5. **Monitor resource usage** during high attack volumes
6. **Secure the monitoring interface** with authentication

### Network Security

- Run on isolated network segment if possible
- Use firewall rules to control access
- Consider using a reverse proxy (nginx) for the web interface
- Enable fail2ban or similar intrusion prevention

## 📈 Analytics & Reporting

The system provides comprehensive analytics:

- **Attack Patterns**: Common command sequences
- **Geographic Distribution**: IP address locations
- **Temporal Analysis**: Attack timing patterns
- **Threat Intelligence**: IOCs and attack signatures
- **Export Functionality**: CSV/JSON data export

## 🎨 Customization

### Frontend Theming

Modify `src/index.css` and Tailwind configuration for custom styling:

```javascript
// tailwind.config.js
module.exports = {
  theme: {
    extend: {
      colors: {
        primary: '#your-color',
        danger: '#your-danger-color'
      }
    }
  }
}
```

### Backend Extensions

Add custom analysis modules:

```python
# custom_analyzers.py
class ThreatAnalyzer:
    def analyze_command_sequence(self, commands):
        # Your custom threat detection logic
        pass
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Legal Notice

This software is intended for educational and research purposes only. Users are responsible for ensuring compliance with applicable laws and regulations. The authors are not responsible for any misuse of this software.

## 🆘 Support

For questions, issues, or contributions:

- 📧 Email: support@honeypot-project.com
- 🐛 Issues: GitHub Issues
- 💬 Discussions: GitHub Discussions
- 📖 Wiki: Project Wiki

## 🙏 Acknowledgments

- Flask and React communities
- Security research community
- Open source contributors
- Beta testers and feedback providers

---

**Built with ❤️ for cybersecurity education and research**