import socket
import threading
import time
import uuid
import os
from datetime import datetime
from database import DatabaseManager
import logging

class FakeSSHHoneypot:
    def __init__(self, host='0.0.0.0', port=2222):
        self.host = host
        self.port = port
        self.db = DatabaseManager()
        self.active_sessions = {}
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging configuration"""
        os.makedirs('logs', exist_ok=True)
        log_filename = f"logs/session_{datetime.now().strftime('%Y-%m-%d')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_filename),
                logging.FileHandler('logs/error.log', mode='a')
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def start_server(self):
        """Start the honeypot SSH server"""
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind((self.host, self.port))
            server_socket.listen(5)
            self.logger.info(f"Honeypot SSH server started on {self.host}:{self.port}")
            print(f"🍯 Honeypot SSH server listening on {self.host}:{self.port}")
            
            while True:
                client_socket, client_address = server_socket.accept()
                client_thread = threading.Thread(
                    target=self.handle_client, 
                    args=(client_socket, client_address)
                )
                client_thread.daemon = True
                client_thread.start()
                
        except Exception as e:
            self.logger.error(f"Server error: {e}")
            print(f"Error starting server: {e}")
        finally:
            server_socket.close()
    
    def handle_client(self, client_socket, client_address):
        """Handle individual client connections"""
        session_id = str(uuid.uuid4())
        ip_address = client_address[0]
        
        self.logger.info(f"New connection from {ip_address} - Session: {session_id}")
        
        try:
            # Send fake SSH banner
            client_socket.send(b"SSH-2.0-OpenSSH_8.3\r\n")
            
            # Simulate SSH handshake
            username = self.fake_authentication(client_socket, session_id, ip_address)
            
            if username:
                # Log successful connection
                self.db.log_connection(session_id, ip_address, username)
                self.active_sessions[session_id] = {
                    'ip': ip_address,
                    'username': username,
                    'start_time': datetime.now(),
                    'socket': client_socket
                }
                
                # Start fake shell session
                self.fake_shell_session(client_socket, session_id, username)
            
        except Exception as e:
            self.logger.error(f"Client handling error: {e}")
        finally:
            if session_id in self.active_sessions:
                self.db.end_connection(session_id)
                del self.active_sessions[session_id]
            client_socket.close()
    
    def fake_authentication(self, client_socket, session_id, ip_address):
        """Simulate SSH authentication process"""
        try:
            # Send login prompt
            client_socket.send(b"login: ")
            username = client_socket.recv(1024).decode().strip()
            
            if not username:
                return None
                
            client_socket.send(b"Password: ")
            password = client_socket.recv(1024).decode().strip()
            
            # Log authentication attempt
            self.logger.info(f"Auth attempt - IP: {ip_address}, User: {username}")
            
            # Always "accept" to keep attackers engaged
            time.sleep(1)  # Simulate auth delay
            client_socket.send(b"Welcome to Ubuntu 20.04.3 LTS\r\n")
            client_socket.send(b"Last login: Wed Dec  1 10:30:45 2021 from 192.168.1.100\r\n")
            
            return username
            
        except Exception as e:
            self.logger.error(f"Authentication error: {e}")
            return None
    
    def fake_shell_session(self, client_socket, session_id, username):
        """Simulate a fake shell environment"""
        current_dir = "/home/user"
        
        try:
            while True:
                # Send shell prompt
                prompt = f"{username}@honeypot:{current_dir}$ "
                client_socket.send(prompt.encode())
                
                # Receive command
                command = client_socket.recv(1024).decode().strip()
                if not command:
                    break
                
                # Log command
                self.db.log_command(session_id, command)
                self.logger.info(f"Command executed - Session: {session_id}, Command: {command}")
                
                # Process fake command
                response = self.process_fake_command(command, current_dir)
                client_socket.send(response.encode())
                
                # Handle directory changes
                if command.startswith('cd '):
                    new_dir = command[3:].strip()
                    if new_dir == "..":
                        current_dir = "/".join(current_dir.split("/")[:-1]) or "/"
                    elif new_dir.startswith("/"):
                        current_dir = new_dir
                    else:
                        current_dir = f"{current_dir}/{new_dir}".replace("//", "/")
                
                if command.lower() in ['exit', 'logout', 'quit']:
                    break
                    
        except Exception as e:
            self.logger.error(f"Shell session error: {e}")
    
    def process_fake_command(self, command, current_dir):
        """Process and respond to fake shell commands"""
        cmd_lower = command.lower().strip()
        
        fake_responses = {
            'ls': 'Documents  Downloads  Music  Pictures  Videos  file.txt  script.sh\n',
            'pwd': f'{current_dir}\n',
            'whoami': 'user\n',
            'id': 'uid=1000(user) gid=1000(user) groups=1000(user)\n',
            'uname -a': 'Linux honeypot 5.4.0-74-generic #83-Ubuntu SMP Sat May 8 02:35:39 UTC 2021 x86_64 x86_64 x86_64 GNU/Linux\n',
            'ps aux': 'USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND\nroot         1  0.0  0.1  19312  1648 ?        Ss   10:30   0:01 /sbin/init\nuser      1234  0.0  0.2  21532  2456 pts/0    Ss   10:31   0:00 bash\n',
            'cat /etc/passwd': 'root:x:0:0:root:/root:/bin/bash\nuser:x:1000:1000:user:/home/user:/bin/bash\n',
            'netstat -an': 'Active Internet connections (servers and established)\nProto Recv-Q Send-Q Local Address           Foreign Address         State\ntcp        0      0 0.0.0.0:22              0.0.0.0:*               LISTEN\n',
            'ifconfig': 'eth0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500\n        inet 192.168.1.100  netmask 255.255.255.0  broadcast 192.168.1.255\n'
        }
        
        if cmd_lower in fake_responses:
            return fake_responses[cmd_lower]
        elif cmd_lower.startswith('cat '):
            filename = cmd_lower[4:].strip()
            # Log file access attempt
            self.db.log_file_access(command.split()[0], filename, f"Attempted to read: {filename}")
            return f"cat: {filename}: No such file or directory\n"
        elif cmd_lower.startswith('echo '):
            return command[5:] + '\n'
        else:
            return f"{command}: command not found\n"
    
    def get_active_sessions(self):
        """Get currently active sessions"""
        return {
            session_id: {
                'ip': info['ip'],
                'username': info['username'],
                'start_time': info['start_time'].isoformat(),
                'duration': str(datetime.now() - info['start_time'])
            }
            for session_id, info in self.active_sessions.items()
        }

if __name__ == "__main__":
    honeypot = FakeSSHHoneypot()
    honeypot.start_server()