import unittest
import json
import os
import tempfile
from auth_module import AuthModule

class TestAuthModule(unittest.TestCase):
    def setUp(self):
        """Set up test environment"""
        self.test_dir = tempfile.mkdtemp()
        self.auth_file = os.path.join(self.test_dir, 'test_auth.json')
        
        # Create test auth file
        test_users = {
            "testuser": "ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f",  # "secret"
            "admin": "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918"     # "admin"
        }
        
        with open(self.auth_file, 'w') as f:
            json.dump(test_users, f)
            
        self.auth = AuthModule(self.auth_file)
    
    def tearDown(self):
        """Clean up test environment"""
        if os.path.exists(self.auth_file):
            os.remove(self.auth_file)
        os.rmdir(self.test_dir)
    
    def test_load_authorized_users(self):
        """Test loading authorized users from file"""
        users = self.auth.load_authorized_users()
        self.assertIn("testuser", users)
        self.assertIn("admin", users)
        self.assertEqual(len(users), 2)
    
    def test_authenticate_valid_user(self):
        """Test authentication with valid credentials"""
        self.assertTrue(self.auth.authenticate_user("testuser", "secret"))
        self.assertTrue(self.auth.authenticate_user("admin", "admin"))
    
    def test_authenticate_invalid_user(self):
        """Test authentication with invalid credentials"""
        self.assertFalse(self.auth.authenticate_user("testuser", "wrongpassword"))
        self.assertFalse(self.auth.authenticate_user("nonexistent", "password"))
        self.assertFalse(self.auth.authenticate_user("admin", "wrongpassword"))
    
    def test_is_whitelisted(self):
        """Test whitelist checking"""
        self.assertTrue(self.auth.is_whitelisted("testuser"))
        self.assertTrue(self.auth.is_whitelisted("admin"))
        self.assertFalse(self.auth.is_whitelisted("nonexistent"))
    
    def test_add_user(self):
        """Test adding new user"""
        initial_count = self.auth.get_user_count()
        success = self.auth.add_user("newuser", "newpassword")
        
        self.assertTrue(success)
        self.assertEqual(self.auth.get_user_count(), initial_count + 1)
        self.assertTrue(self.auth.is_whitelisted("newuser"))
        self.assertTrue(self.auth.authenticate_user("newuser", "newpassword"))
    
    def test_get_user_count(self):
        """Test user count functionality"""
        self.assertEqual(self.auth.get_user_count(), 2)
        
        # Add user and check count increases
        self.auth.add_user("tempuser", "temppass")
        self.assertEqual(self.auth.get_user_count(), 3)
    
    def test_auth_file_not_exists(self):
        """Test behavior when auth file doesn't exist"""
        nonexistent_file = os.path.join(self.test_dir, 'nonexistent.json')
        auth = AuthModule(nonexistent_file)
        
        self.assertEqual(auth.get_user_count(), 0)
        self.assertFalse(auth.is_whitelisted("anyone"))
    
    def test_save_and_reload_users(self):
        """Test saving and reloading users"""
        # Add a user
        self.auth.add_user("persistent", "password123")
        
        # Create new instance to reload from file
        new_auth = AuthModule(self.auth_file)
        
        self.assertTrue(new_auth.is_whitelisted("persistent"))
        self.assertTrue(new_auth.authenticate_user("persistent", "password123"))
        self.assertEqual(new_auth.get_user_count(), 3)

if __name__ == '__main__':
    unittest.main()