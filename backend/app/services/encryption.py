from cryptography.fernet import Fernet

from backend.app.core.config import get_settings


def _get_cipher() -> Fernet:
    token_key = get_settings().token_key
    if not token_key:
        raise ValueError("Token Encryption is MISSING!")
    return Fernet(token_key.encode())


def encrypt_token(token: str) -> str:
    encrypted_token = _get_cipher().encrypt(token.encode())
    return encrypted_token.decode()


def decrypt_token(encrypted_token: str) -> str:
    decrypted_token = _get_cipher().decrypt(encrypted_token.encode())
    return decrypted_token.decode()
