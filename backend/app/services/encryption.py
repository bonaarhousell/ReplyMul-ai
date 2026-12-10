from cryptography.fernet import Fernet
from dotenv import load_dotenv

import os

load_dotenv()

key = os.getenv("TOKEN_KEY")

if not key:
    raise ValueError("Token Encryption is MISSING!")

cipher = Fernet(key.encode())

def encrypt_token(token: str) -> str :
    encrypted_token = cipher.encrypt(token.encode())
    return encrypted_token.decode()

def decrypt_token(encrypted_token: str) -> str:
    decrypted_token = cipher.encrypt(encrypted_token.encode())
    return decrypted_token.decode()

