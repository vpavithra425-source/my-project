from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

keys_dir = Path("keys")
keys_dir.mkdir(exist_ok=True)

# Generate Ed25519 signing keys.
private_key = Ed25519PrivateKey.generate()
public_key = private_key.public_key()

# Save the private key in PEM format.
(keys_dir / "client_private.pem").write_bytes(
    private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
)

# Save the public key in hexadecimal format.
public_bytes = public_key.public_bytes(
    encoding=serialization.Encoding.Raw,
    format=serialization.PublicFormat.Raw
)

(keys_dir / "client_public.hex").write_text(
    public_bytes.hex(),
    encoding="utf-8"
)

print("Ed25519 key pair generated successfully.")
print("Private key: keys/client_private.pem")
print("Public key: keys/client_public.hex")
