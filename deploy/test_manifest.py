import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization as pem
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import manifest


class ReleaseTest(unittest.TestCase):
    def test_signature_and_drift(self):
        env = {name + "_DIGEST": "b" * 64 for name in
               ("API", "WEB", "NGINX", "TUNNEL", "NODE", "PYTHON")}
        with TemporaryDirectory() as tmp, patch.dict(os.environ, env, RELEASE="a" * 40):
            private, public, data = (Path(tmp) / name for name in ("key", "pub", "manifest"))
            key = Ed25519PrivateKey.generate()
            private.write_bytes(key.private_bytes(pem.Encoding.PEM, pem.PrivateFormat.PKCS8,
                                                  pem.NoEncryption()))
            public.write_bytes(key.public_key().public_bytes(
                pem.Encoding.PEM, pem.PublicFormat.SubjectPublicKeyInfo))
            manifest.sign(private, data)
            manifest.verify(public, data)
            with patch.dict(os.environ, API_DIGEST="c" * 64), self.assertRaises(ValueError):
                manifest.verify(public, data)
            with patch.object(manifest, "CONFIG", ()), self.assertRaises(ValueError):
                manifest.verify(public, data)
            data.write_bytes(data.read_bytes() + b" ")
            with self.assertRaises(InvalidSignature):
                manifest.verify(public, data)


if __name__ == "__main__":
    unittest.main()
