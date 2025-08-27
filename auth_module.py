import json
import hashlib
import os
from typing import Dict, Optional

class AuthModule:
    def __init__(self, auth_file: str = "auth_users.json"):
        self.auth_file = auth_file
        self.authorized_users = self.load_authorized_users()
    
    def load_authorized_users(self) -> Dict[str, str]:
        """Load authorized users from JSON file"""
        try:
            if os.path.exists(self.auth_file):
                with open(self.auth_file, 'r') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            print(f"Error loading auth users: {e}")
            return {}
    
    def authenticate_user(self, username: str, password: str) -> bool:
        """Check if user credentials are valid"""
        if username in self.authorized_users:
            stored_hash = self.authorized_users[username]
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            return stored_hash == password_hash
        return False
    
    def is_whitelisted(self, username: str) -> bool:
        """Check if username is in whitelist"""
        return username in self.authorized_users
    
    def add_user(self, username: str, password: str) -> bool:
        """Add new authorized user"""
        try:
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            self.authorized_users[username] = password_hash
            self.save_authorized_users()
            return True
        except Exception as e:
            print(f"Error adding user: {e}")
            return False
    
    def save_authorized_users(self):
        """Save authorized users to JSON file"""
        try:
            with open(self.auth_file, 'w') as f:
                json.dump(self.authorized_users, f, indent=2)
        except Exception as e:
            print(f"Error saving auth users: {e}")
    
    def get_user_count(self) -> int:
        """Get number of authorized users"""
        return len(self.authorized_users)