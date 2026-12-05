from datetime import datetime, timedelta, timezone
from pathlib import Path
import ipaddress

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa


certificate_dir = Path("certificates")
certificate_dir.mkdir(exist_ok=True)

# Generate the server's private key.
private_key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048
)

# Identify the local demo server.
subject = issuer = x509.Name([
    x509.NameAttribute(NameOID.COMMON_NAME, "localhost")
])

now = datetime.now(timezone.utc)

certificate = (
    x509.CertificateBuilder()
    .subject_name(subject)
    .issuer_name(issuer)
    .public_key(private_key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - timedelta(minutes=1))
    .not_valid_after(now + timedelta(days=365))
    .add_extension(
        x509.SubjectAlternativeName([
            x509.DNSName("localhost"),
            x509.IPAddress(ipaddress.ip_address("127.0.0.1"))
        ]),
        critical=False
    )
    .sign(private_key, hashes.SHA256())
)

# Save the private key. Keep this file secret.
(certificate_dir / "server.key").write_bytes(
    private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
)

# Save the public certificate for client verification.
(certificate_dir / "server.crt").write_bytes(
    certificate.public_bytes(serialization.Encoding.PEM)
)

print("TLS certificate generated successfully.")
print("Public certificate: certificates/server.crt")
print("Private key: certificates/server.key")
