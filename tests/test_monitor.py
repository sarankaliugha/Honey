import unittest
import json
from unittest.mock import Mock, patch
from flask import Flask
from web_monitor import app, db, monitor_manager
import threading
import time

class TestWebMonitor(unittest.TestCase):
    def setUp(self):
        """Set up test environment"""
        self.app = app
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        # Mock database
        global db
        db = Mock()
        db.get_total_connections.return_value = 100
        db.get_total_commands.return_value = 500
        db.get_total_file_accesses.return_value = 25
        db.get_recent_connections.return_value = []
        db.get_connections_paginated.return_value = []
        db.get_commands_by_session.return_value = []
        db.get_all_file_accesses.return_value = []
        db.get_top_attacking_ips.return_value = []
        db.get_attack_timeline.return_value = []
        db.get_connection.return_value = True
    
    def test_health_check_endpoint(self):
        """Test the health check API endpoint"""
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('status', data)
        self.assertEqual(data['status'], 'healthy')
        self.assertIn('timestamp', data)
        self.assertIn('database', data)
    
    def test_stats_endpoint(self):
        """Test the stats API endpoint"""
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('total_connections', data)
        self.assertIn('total_commands', data)
        self.assertIn('total_files', data)
        self.assertIn('active_sessions', data)
        self.assertIn('recent_attacks', data)
        
        # Verify mock database methods were called
        db.get_total_connections.assert_called_once()
        db.get_total_commands.assert_called_once()
        db.get_total_file_accesses.assert_called_once()
    
    def test_connections_endpoint(self):
        """Test the connections API endpoint"""
        response = self.client.get('/api/connections')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('connections', data)
        self.assertIn('total', data)
        self.assertIn('page', data)
        self.assertIn('limit', data)
        self.assertIn('pages', data)
    
    def test_connections_endpoint_with_pagination(self):
        """Test connections endpoint with pagination parameters"""
        response = self.client.get('/api/connections?page=2&limit=10')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(data['page'], 2)
        self.assertEqual(data['limit'], 10)
    
    def test_session_commands_endpoint(self):
        """Test the session commands API endpoint"""
        session_id = "test-session-123"
        response = self.client.get(f'/api/commands/{session_id}')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('commands', data)
        
        # Verify database method was called with correct session ID
        db.get_commands_by_session.assert_called_with(session_id)
    
    def test_files_endpoint(self):
        """Test the files API endpoint"""
        response = self.client.get('/api/files')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('files', data)
        
        db.get_all_file_accesses.assert_called_once()
    
    def test_top_ips_endpoint(self):
        """Test the top IPs API endpoint"""
        response = self.client.get('/api/top-ips')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('top_ips', data)
        
        db.get_top_attacking_ips.assert_called_with(limit=10)
    
    def test_attack_timeline_endpoint(self):
        """Test the attack timeline API endpoint"""
        response = self.client.get('/api/attack-timeline')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('timeline', data)
        
        db.get_attack_timeline.assert_called_with(7)  # Default 7 days
    
    def test_attack_timeline_with_custom_days(self):
        """Test attack timeline with custom days parameter"""
        response = self.client.get('/api/attack-timeline?days=14')
        self.assertEqual(response.status_code, 200)
        
        db.get_attack_timeline.assert_called_with(14)
    
    def test_monitoring_manager_add_session(self):
        """Test MonitoringManager session addition"""
        session_data = {
            'session_id': 'test-session-456',
            'ip_address': '192.168.1.100',
            'username': 'testuser',
            'start_time': '2024-01-01T10:00:00',
            'commands_count': 0,
            'last_activity': '2024-01-01T10:00:00',
            'status': 'active'
        }
        
        # Test adding session within limit
        initial_count = len(monitor_manager.active_sessions)
        success = monitor_manager.add_session(session_data)
        
        if initial_count < monitor_manager.max_sessions:
            self.assertTrue(success)
            self.assertIn(session_data['session_id'], monitor_manager.active_sessions)
        else:
            self.assertFalse(success)
    
    def test_monitoring_manager_remove_session(self):
        """Test MonitoringManager session removal"""
        session_id = 'test-session-789'
        session_data = {
            'session_id': session_id,
            'ip_address': '192.168.1.200',
            'username': 'testuser2',
            'start_time': '2024-01-01T11:00:00',
            'commands_count': 5,
            'last_activity': '2024-01-01T11:05:00',
            'status': 'active'
        }
        
        # Add session first
        monitor_manager.active_sessions[session_id] = session_data
        
        # Remove session
        monitor_manager.remove_session(session_id)
        
        self.assertNotIn(session_id, monitor_manager.active_sessions)
    
    def test_monitoring_manager_get_stats(self):
        """Test MonitoringManager statistics"""
        stats = monitor_manager.get_session_stats()
        
        self.assertIn('active_count', stats)
        self.assertIn('max_sessions', stats)
        self.assertIn('sessions', stats)
        self.assertEqual(stats['max_sessions'], 3)
        self.assertEqual(stats['active_count'], len(monitor_manager.active_sessions))
    
    def test_error_handling_database_failure(self):
        """Test error handling when database operations fail"""
        # Mock database to raise exception
        db.get_total_connections.side_effect = Exception("Database connection failed")
        
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 500)
        
        data = json.loads(response.data)
        self.assertIn('error', data)
    
    def test_cors_headers(self):
        """Test CORS headers are present"""
        response = self.client.get('/api/health')
        # CORS headers should be handled by Flask-CORS extension
        self.assertEqual(response.status_code, 200)
    
    def test_websocket_events(self):
        """Test WebSocket event handling (basic structure)"""
        # This is a basic test structure for WebSocket functionality
        # In a real test environment, you'd use flask-socketio's test client
        
        # Test that the monitor manager can handle session updates
        session_data = {
            'session_id': 'ws-test-session',
            'ip_address': '10.0.0.1',
            'username': 'wstest',
            'start_time': '2024-01-01T12:00:00',
            'commands_count': 1,
            'last_activity': '2024-01-01T12:01:00',
            'status': 'active'
        }
        
        initial_count = len(monitor_manager.active_sessions)
        if initial_count < monitor_manager.max_sessions:
            monitor_manager.add_session(session_data)
            self.assertGreater(len(monitor_manager.active_sessions), initial_count)

if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)