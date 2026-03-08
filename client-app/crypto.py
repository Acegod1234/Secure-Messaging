"""
Cryptographic operations for the client.
All encryption/decryption happens here — the server never sees plaintext.

Algorithms used:
- RSA-OAEP (2048-bit): Asymmetric encryption for key exchange
- AES-256-GCM: Symmetric encryption for message content (authenticated encryption)
- Key files stored as PEM on disk (file persistence requirement)
"""

import os
import base64
import logging
from Crypto.PublicKey import RSA
from Crypto.Cipher import AES, PKCS1_OAEP
from Crypto.Random import get_random_bytes

logger = logging.getLogger(__name__)

RSA_KEY_SIZE = 2048
AES_KEY_SIZE = 32  # 256 bits


def generate_rsa_keypair(save_dir: str = ".") -> tuple[str, str]:
    """
    Generate a 2048-bit RSA keypair and save as PEM files.
    Returns (public_key_pem, private_key_pem) as strings.
    File persistence: keys saved to disk so they persist across sessions.
    """
    key = RSA.generate(RSA_KEY_SIZE)
    private_pem = key.export_key().decode("utf-8")
    public_pem = key.publickey().export_key().decode("utf-8")

    os.makedirs(save_dir, exist_ok=True)
    with open(os.path.join(save_dir, "private_key.pem"), "w") as f:
        f.write(private_pem)
    with open(os.path.join(save_dir, "public_key.pem"), "w") as f:
        f.write(public_pem)

    logger.info(f"RSA keypair generated and saved to {save_dir}")
    return public_pem, private_pem


def load_private_key(key_dir: str = ".") -> str:
    """Load private key PEM from disk. Raises FileNotFoundError if not found."""
    path = os.path.join(key_dir, "private_key.pem")
    with open(path, "r") as f:
        return f.read()


def load_public_key(key_dir: str = ".") -> str:
    """Load public key PEM from disk."""
    path = os.path.join(key_dir, "public_key.pem")
    with open(path, "r") as f:
        return f.read()


def encrypt_message(plaintext: str, recipient_public_key_pem: str) -> str:
    """
    Hybrid encryption: AES-256-GCM for message, RSA-OAEP for AES key.
    
    Process:
    1. Generate a random 256-bit AES session key
    2. Encrypt the message with AES-GCM (provides confidentiality + integrity)
    3. Encrypt the AES key with recipient's RSA public key
    4. Bundle: [encrypted_key_len(4 bytes)] + [encrypted_key] + [nonce(16)] + [tag(16)] + [ciphertext]
    5. Base64-encode the whole bundle for safe transmission
    
    Returns: base64-encoded encrypted blob
    """
    # Step 1: Generate AES session key
    aes_key = get_random_bytes(AES_KEY_SIZE)

    # Step 2: Encrypt message with AES-256-GCM
    cipher_aes = AES.new(aes_key, AES.MODE_GCM)
    ciphertext, tag = cipher_aes.encrypt_and_digest(plaintext.encode("utf-8"))
    nonce = cipher_aes.nonce  # 16 bytes

    # Step 3: Encrypt AES key with recipient's RSA public key
    recipient_key = RSA.import_key(recipient_public_key_pem)
    cipher_rsa = PKCS1_OAEP.new(recipient_key)
    encrypted_aes_key = cipher_rsa.encrypt(aes_key)

    # Step 4: Pack into a single binary blob
    key_len = len(encrypted_aes_key).to_bytes(4, byteorder="big")
    bundle = key_len + encrypted_aes_key + nonce + tag + ciphertext

    # Step 5: Base64 encode
    return base64.b64encode(bundle).decode("utf-8")


def decrypt_message(encrypted_blob: str, private_key_pem: str) -> str:
    """
    Decrypt a message encrypted with encrypt_message().
    Reverses the hybrid encryption process.
    Raises ValueError if decryption fails (tampered data or wrong key).
    """
    try:
        bundle = base64.b64decode(encrypted_blob)

        # Unpack the bundle
        key_len = int.from_bytes(bundle[:4], byteorder="big")
        offset = 4
        encrypted_aes_key = bundle[offset:offset + key_len]
        offset += key_len
        nonce = bundle[offset:offset + 16]
        offset += 16
        tag = bundle[offset:offset + 16]
        offset += 16
        ciphertext = bundle[offset:]

        # Decrypt AES key using RSA private key
        private_key = RSA.import_key(private_key_pem)
        cipher_rsa = PKCS1_OAEP.new(private_key)
        aes_key = cipher_rsa.decrypt(encrypted_aes_key)

        # Decrypt message using AES-GCM (tag verification included)
        cipher_aes = AES.new(aes_key, AES.MODE_GCM, nonce=nonce)
        plaintext = cipher_aes.decrypt_and_verify(ciphertext, tag)

        return plaintext.decode("utf-8")

    except (ValueError, KeyError, TypeError) as e:
        logger.error(f"Decryption failed: {e}")
        raise ValueError("Decryption failed — message may be tampered or key is wrong")
