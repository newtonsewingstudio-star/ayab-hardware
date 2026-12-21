"""Use the same private PKCS8 file on either development computer."""
import os, sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization as ser
root = Path(__file__).resolve().parent
path = Path(os.getenv("AYAB_SIGNING_KEY", Path.home()/"AppData"/"Local"/"AYAB-V30"/"signer.pem")).resolve()

def load(create=False):
    if path.is_relative_to(root):
        raise ValueError("Keep the signer outside the project")
    if create and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        key = ec.generate_private_key(ec.SECP256R1())
        with path.open("xb") as f:
            f.write(key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()))
    key = ser.load_pem_private_key(path.read_bytes(), password=None)
    if not isinstance(key, ec.EllipticCurvePrivateKey) or not isinstance(key.curve, ec.SECP256R1):
        raise ValueError("Expected P-256 signer")
    return key

if __name__ == "__main__":
    if sys.argv[1:] != ["--new-usb-key"]:
        raise SystemExit("Use --new-usb-key only for an intentional USB rekey")
    pub = load(True).public_key().public_bytes(ser.Encoding.DER, ser.PublicFormat.SubjectPublicKeyInfo)
    (root/"src"/"ota_pub.h").write_text("static const unsigned char pub[]={"+",".join(map(str,pub))+"};\n")
