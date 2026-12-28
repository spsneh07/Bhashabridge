"""Local cached images only. No published ports, credentials or external networks."""
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from manifest import config_hashes
import json
from pathlib import Path
import subprocess
import tempfile
import time
import uuid

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

root = Path(__file__).resolve().parent
images = {
    "api": "bridge-api@sha256:59d267b048ff984b1c4a1b39e30e869c4ecdac35d8371832a7c4b56ec283785b",
    "web": "bridge-web@sha256:4030c5e802018618fb092230fefff50d5cd7c4a93aef3abc9babc096ac01a308",
    "nginx": "nginx@sha256:25a0ee122bb000ec1286aa01f6dd34c8e01fb1a2c730e723398c513093cdc2c8",
    "python": "python@sha256:4766d8b510c428e595d74b9cc5bbb2fae8e26316fffb4adc89908d79aacd58a2",
    "node": "node@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202"
}

def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=60).strip()


def certificate(folder):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "proxy.internal")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=1)).not_valid_after(now + timedelta(hours=1))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("proxy.internal")]), False)
            .sign(key, hashes.SHA256()))
    pem = serialization.Encoding.PEM
    (folder / "origin.crt").write_bytes(cert.public_bytes(pem))
    (folder / "origin.key").write_bytes(key.private_bytes(
        pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))


def run(stack, folder):
    labels = {}
    for service, tag in images.items():
        info = json.loads(docker("image", "inspect", tag))[0]
        if service in ("web", "api"):
            labels[service] = info["Config"]["Labels"]["org.opencontainers.image.revision"]
    if labels["api"] != labels["web"] or labels["api"] != "d41f4c24d40a1e15a7c93bf8949b0027f65441fe":
        raise ValueError("Mismatched rehearsal labels")
    print(json.dumps(dict(images=images, revisions=labels, config=config_hashes()), indent=2), flush=True)
    prefix = "bb-" + uuid.uuid4().hex[:10]
    edge, front = prefix + "-edge", prefix + "-front"
    for i, net in enumerate([edge, front], 1):
        network = docker("network", "create", "--internal", "--subnet", f"172.29.{i}.0/29", net)
        stack.callback(docker, "network", "rm", network)

    def start(service, networks, mounts, *command):
        args = ["run", "--pull=never", "-d", "--read-only", "--tmpfs", "/tmp",
                "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=101:101"]
        for net in networks:
            args.extend(["--network", net])
        for src, dest in mounts.items():
            args.extend(["-v", f"{src}:{dest}:ro"])
        cid = docker(*args, "--entrypoint", command[0], images[service], *command[1:])
        stack.callback(docker, "rm", "-f", cid)
        return cid

    certificate(folder)
    (folder / 'origin.key').chmod(0o444)
    probe = {root / "probe.py": "/probe.py"}
    web = start("python", [f"name={front},ip=172.29.2.3"], probe, "python", "-IB", "/probe.py", "web")
    proxy = start("nginx", [f"name={edge},ip=172.29.1.3", f"name={front},ip=172.29.2.2"],
                  {root / "nginx.conf": "/etc/nginx/nginx.conf",
                   root / "identity.js": "/etc/nginx/identity.js", folder / "origin.key": "/run/secrets/origin.key",
                   folder / "origin.crt": "/run/secrets/origin.crt"},
                  "nginx", "-g", "daemon off;")
    docker("exec", proxy, "nginx", "-t")
    print("njs", docker("exec", proxy, "njs", "-v"), flush=True)
    start("python", ["container:" + proxy], {root / "deadline.py": "/deadline.py"},
          "python", "-IB", "/deadline.py")
    mounts = {**probe, folder / "origin.crt": "/origin.crt"}
    outsider = start("python", [f"name={edge},ip=172.29.1.4"], mounts, "sleep", "120")
    subprocess.run(["docker", "exec", outsider, "python", "-IB", "/probe.py", "outsider"],
                   check=True, timeout=10)
    client = start("python", [f"name={edge},ip=172.29.1.2"],
                   mounts, "sleep", "120")
    subprocess.run(["docker", "exec", client, "python", "-IB", "/probe.py", "client"],
                   check=True, timeout=95)
    time.sleep(.5)
    cancellations = [float(line) for line in docker("logs", web).splitlines()]
    if len(cancellations) != 17 or cancellations[15] - cancellations[0] > 1:
        raise ValueError("Missing upstream cancellations")
    print("17 upstream cancellations confirmed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as cleanup:
        run(cleanup, Path(tmp))
