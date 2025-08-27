import paramiko
import socket
import threading
import logging
from auth_module import AuthModule

class RealSSHRedirect:
    def __init__(self, real_ssh_host='localhost', real_ssh_port=22, listen_port=2223):
        self.real_ssh_host = real_ssh_host
        self.real_ssh_port = real_ssh_port
        self.listen_port = listen_port
        self.auth = AuthModule()
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging for SSH redirect"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - SSH-REDIRECT - %(message)s',
            handlers=[
                logging.FileHandler('logs/ssh_redirect.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def start_redirect_server(self):
        """Start the SSH redirect server for authorized users"""
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind(('0.0.0.0', self.listen_port))
            server_socket.listen(5)
            self.logger.info(f"SSH Redirect server started on port {self.listen_port}")
            print(f"🔒 SSH Redirect server listening on port {self.listen_port}")
            
            while True:
                client_socket, client_address = server_socket.accept()
                client_thread = threading.Thread(
                    target=self.handle_authorized_client,
                    args=(client_socket, client_address)
                )
                client_thread.daemon = True
                client_thread.start()
                
        except Exception as e:
            self.logger.error(f"Redirect server error: {e}")
            print(f"Error starting redirect server: {e}")
        finally:
            server_socket.close()
    
    def handle_authorized_client(self, client_socket, client_address):
        """Handle authorized client and redirect to real SSH"""
        ip_address = client_address[0]
        self.logger.info(f"Authorized connection attempt from {ip_address}")
        
        try:
            # Authenticate user first
            username, password = self.get_credentials(client_socket)
            
            if self.auth.authenticate_user(username, password):
                self.logger.info(f"Authorized user {username} from {ip_address}")
                
                # Establish connection to real SSH server
                real_ssh_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                real_ssh_socket.connect((self.real_ssh_host, self.real_ssh_port))
                
                # Start bidirectional data forwarding
                self.forward_data(client_socket, real_ssh_socket)
            else:
                self.logger.warning(f"Failed auth for {username} from {ip_address}")
                client_socket.send(b"Authentication failed\r\n")
                
        except Exception as e:
            self.logger.error(f"Client handling error: {e}")
        finally:
            client_socket.close()
    
    def get_credentials(self, client_socket):
        """Get username and password from client"""
        try:
            client_socket.send(b"SSH Redirect - Username: ")
            username = client_socket.recv(1024).decode().strip()
            
            client_socket.send(b"Password: ")
            password = client_socket.recv(1024).decode().strip()
            
            return username, password
        except:
            return None, None
    
    def forward_data(self, client_socket, server_socket):
        """Forward data bidirectionally between client and real SSH server"""
        def forward(source, destination, direction):
            try:
                while True:
                    data = source.recv(4096)
                    if not data:
                        break
                    destination.send(data)
                    self.logger.debug(f"Forwarded {len(data)} bytes {direction}")
            except:
                pass
            finally:
                source.close()
                destination.close()
        
        # Start forwarding in both directions
        client_to_server = threading.Thread(
            target=forward, 
            args=(client_socket, server_socket, "client->server")
        )
        server_to_client = threading.Thread(
            target=forward, 
            args=(server_socket, client_socket, "server->client")
        )
        
        client_to_server.daemon = True
        server_to_client.daemon = True
        
        client_to_server.start()
        server_to_client.start()
        
        client_to_server.join()
        server_to_client.join()
    
    def create_ssh_tunnel(self, username, password, target_host, target_port):
        """Create SSH tunnel using paramiko"""
        try:
            ssh_client = paramiko.SSHClient()
            ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            ssh_client.connect(
                hostname=self.real_ssh_host,
                port=self.real_ssh_port,
                username=username,
                password=password,
                timeout=10
            )
            
            transport = ssh_client.get_transport()
            channel = transport.open_channel(
                "direct-tcpip",
                (target_host, target_port),
                ('localhost', 0)
            )
            
            return ssh_client, channel
            
        except Exception as e:
            self.logger.error(f"SSH tunnel error: {e}")
            return None, None

if __name__ == "__main__":
    redirect = RealSSHRedirect()
    redirect.start_redirect_server()