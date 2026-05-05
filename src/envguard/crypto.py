"""Encryption and decryption of .env files using AES-256-GCM."""

from __future__ import annotations

import base64
import getpass
import hashlib
import json
import os
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def _derive_key(password: str, salt: bytes) -> bytes:
    """Derive a 256-bit key from password using PBKDF2."""
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def encrypt_file(input_path: Path, output_path: Path | None = None, password: str | None = None) -> Path:
    """Encrypt an env file with AES-256-GCM."""
    if password is None:
        password = getpass.getpass("🔐 Enter encryption password: ")
        confirm = getpass.getpass("🔐 Confirm password: ")
        if password != confirm:
            raise ValueError("Passwords do not match.")

    plaintext = input_path.read_bytes()
    salt = os.urandom(16)
    key = _derive_key(password, salt)
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, None)

    # Format: salt (16) + nonce (12) + ciphertext (variable)
    encrypted = salt + nonce + ciphertext

    if output_path is None:
        output_path = input_path.with_suffix(input_path.suffix + ".enc")

    output_path.write_bytes(encrypted)
    return output_path


def decrypt_file(input_path: Path, output_path: Path | None = None, password: str | None = None) -> Path:
    """Decrypt an env file encrypted with AES-256-GCM."""
    if password is None:
        password = getpass.getpass("🔐 Enter decryption password: ")

    data = input_path.read_bytes()
    salt = data[:16]
    nonce = data[16:28]
    ciphertext = data[28:]

    key = _derive_key(password, salt)
    aesgcm = AESGCM(key)

    try:
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    except Exception:
        raise ValueError("Decryption failed. Wrong password or corrupted file.")

    if output_path is None:
        # Remove .enc suffix
        stem = input_path.stem
        output_path = input_path.with_name(stem)

    output_path.write_bytes(plaintext)
    return output_path
