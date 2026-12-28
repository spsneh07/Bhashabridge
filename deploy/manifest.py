"""Sign or verify the approved release environment and exact deployment files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

CONFIG = ("compose.yaml", "deadline.py", "identity.js", "nginx.conf",
          "egress.nft", "tunnel.example.yml")
ROOT = Path(__file__).resolve().parent


def config_hashes(root=ROOT):
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in CONFIG}


def payload(root=ROOT):
    fields = {"RELEASE": 40}
    for image in ("API", "WEB", "NGINX", "TUNNEL", "NODE", "PYTHON"):
        fields[image + "_DIGEST"] = 64
    values = {name: os.environ[name] for name in fields}
    for name, size in fields.items():
        if not re.fullmatch("[0-9a-f]{%d}" % size, values[name]):
            raise ValueError("Invalid " + name)
    return json.dumps(dict(images=values, config=config_hashes(root)),
                      sort_keys=True, indent=2).encode()


def sign(key, path):
    private = serialization.load_pem_private_key(key.read_bytes(), password=None)
    if not isinstance(private, Ed25519PrivateKey):
        raise ValueError("Expected Ed25519")
    data = payload()
    with path.open("xb") as output:
        output.write(data)
    with Path(str(path) + ".sig").open("xb") as output:
        output.write(private.sign(data))


def verify(key, path):
    public = serialization.load_pem_public_key(key.read_bytes())
    if not isinstance(public, Ed25519PublicKey):
        raise ValueError("Expected Ed25519")
    data = path.read_bytes()
    public.verify(Path(str(path) + ".sig").read_bytes(), data)
    if data != payload():
        raise ValueError("Release environment or config mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["sign", "verify"])
    parser.add_argument("key", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    (sign if args.action == "sign" else verify)(args.key, args.manifest)
    print("Release manifest", args.action, "OK")
