import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

class Crypto:
    def __init__(self, master_key: str):
        if len(master_key) != 32:
            raise ValueError("Master key must be exactly 32 bytes")
        
        # Convert master key to bytes
        if len(master_key) == 64:  # Hex
            self.master_key = bytes.fromhex(master_key)
        else:  # Assume base64
            self.master_key = master_key.encode('utf-8')[:32]
        
        # Derive encryption key
        salt = b'telegram_bot_salt'  # Fixed salt for consistency
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.master_key))
        self.cipher = Fernet(key)
    
    def encrypt(self, text: str) -> bytes:
        """Encrypt text and return as bytes"""
        return self.cipher.encrypt(text.encode('utf-8'))
    
    def decrypt(self, encrypted_data: bytes) -> str:
        """Decrypt bytes and return as string"""
        return self.cipher.decrypt(encrypted_data).decode('utf-8')
    
    @staticmethod
    def generate_master_key() -> str:
        """Generate a random 32-byte master key"""
        return os.urandom(32).hex()



