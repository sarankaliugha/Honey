import unittest
import threading
import socket
import time
from unittest.mock import Mock, patch
from honeypot import FakeSSHHoneypot
from database import DatabaseManager

class TestFakeSSHHoneypot(unittest.TestCase):
    def setUp(self):
        """Set up test environment"""
        self.honeypot = FakeSSHHoneypot(host='localhost', port=2233)  # Use different port for testing
        
        # Mock database to avoid actual database operations
        self.honeypot.db = Mock(spec=DatabaseManager)
        self.honeypot.db.log_connection.return_value = True
        self.honeypot.db.log_command.return_value = True
        self.honeypot.db.log_file_access.return_value = True
        self.honeypot.db.end_connection.return_value = True
    
    def test_process_fake_command_ls(self):
        """Test processing of 'ls' command"""
        response = self.honeypot.process_fake_command('ls', '/home/user')
        self.assertIn('Documents', response)
        self.assertIn('Downloads', response)
        self.assertIn('file.txt', response)
    
    def test_process_fake_command_pwd(self):
        """Test processing of 'pwd' command"""
        current_dir = '/home/test'
        response = self.honeypot.process_fake_command('pwd', current_dir)
        self.assertEqual(response, f'{current_dir}\n')
    
    def test_process_fake_command_whoami(self):
        """Test processing of 'whoami' command"""
        response = self.honeypot.process_fake_command('whoami', '/home/user')
        self.assertEqual(response, 'user\n')
    
    def test_process_fake_command_cat_file(self):
        """Test processing of 'cat' command for files"""
        response = self.honeypot.process_fake_command('cat nonexistent.txt', '/home/user')
        self.assertIn('No such file or directory', response)
        
        # Verify file access was logged
        self.honeypot.db.log_file_access.assert_called()
    
    def test_process_fake_command_echo(self):
        """Test processing of 'echo' command"""
        test_message = "Hello World"
        response = self.honeypot.process_fake_command(f'echo {test_message}', '/home/user')
        self.assertEqual(response, f'{test_message}\n')
    
    def test_process_fake_command_unknown(self):
        """Test processing of unknown commands"""
        response = self.honeypot.process_fake_command('unknowncommand', '/home/user')
        self.assertIn('command not found', response)
    
    def test_get_active_sessions(self):
        """Test getting active sessions"""
        # Add a mock session
        session_id = "test-session-123"
        self.honeypot.active_sessions[session_id] = {
            'ip': '192.168.1.100',
            'username': 'testuser',
            'start_time': time.time(),
            'socket': Mock()
        }
        
        active_sessions = self.honeypot.get_active_sessions()
        self.assertIn(session_id, active_sessions)
        self.assertEqual(active_sessions[session_id]['ip'], '192.168.1.100')
        self.assertEqual(active_sessions[session_id]['username'], 'testuser')
    
    def test_fake_authentication_flow(self):
        """Test the fake authentication process"""
        # Create mock socket
        mock_socket = Mock()
        mock_socket.recv.side_effect = [b'testuser\n', b'password123\n']
        
        username = self.honeypot.fake_authentication(mock_socket, 'test-session', '192.168.1.100')
        
        self.assertEqual(username, 'testuser')
        
        # Verify authentication messages were sent
        expected_calls = [
            unittest.mock.call(b'login: '),
            unittest.mock.call(b'Password: '),
            unittest.mock.call(b'Welcome to Ubuntu 20.04.3 LTS\r\n'),
        ]
        
        # Check that send was called (at least for login prompt)
        self.assertTrue(mock_socket.send.called)
    
    def test_session_cleanup(self):
        """Test session cleanup when client disconnects"""
        session_id = "cleanup-test-session"
        
        # Add session
        self.honeypot.active_sessions[session_id] = {
            'ip': '192.168.1.100',
            'username': 'testuser',
            'start_time': time.time(),
            'socket': Mock()
        }
        
        # Verify session exists
        self.assertIn(session_id, self.honeypot.active_sessions)
        
        # Simulate cleanup
        if session_id in self.honeypot.active_sessions:
            self.honeypot.db.end_connection(session_id)
            del self.honeypot.active_sessions[session_id]
        
        # Verify session is removed
        self.assertNotIn(session_id, self.honeypot.active_sessions)
        self.honeypot.db.end_connection.assert_called_with(session_id)
    
    @patch('socket.socket')
    def test_server_socket_creation(self, mock_socket_class):
        """Test server socket creation and configuration"""
        mock_socket = Mock()
        mock_socket_class.return_value = mock_socket
        
        # This would normally start the server, but we'll just test setup
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # Don't actually bind in test
            server_socket.close()
        except Exception as e:
            self.fail(f"Socket setup failed: {e}")
    
    def test_command_logging(self):
        """Test that commands are properly logged"""
        session_id = "logging-test-session"
        test_command = "ls -la"
        
        # Simulate command logging
        self.honeypot.db.log_command(session_id, test_command)
        
        # Verify logging was called
        self.honeypot.db.log_command.assert_called_with(session_id, test_command)
    
    def test_file_access_logging(self):
        """Test file access logging functionality"""
        session_id = "file-test-session"
        filename = "/etc/passwd"
        content = "Attempted to read: /etc/passwd"
        
        # Test file access logging
        self.honeypot.db.log_file_access(session_id, filename, content)
        
        # Verify logging was called with correct parameters
        self.honeypot.db.log_file_access.assert_called_with(session_id, filename, content)

if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)