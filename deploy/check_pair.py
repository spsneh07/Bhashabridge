"""Read only local image metadata. Export the approved manifest first."""
import os
import re
import subprocess


def verify(release, inspect):
    if not re.fullmatch("[0-9a-f]{40}", release):
        raise ValueError("Expected full Git revision")
    for service in ("api", "web"):
        digest = os.environ[service.upper() + "_DIGEST"]
        if not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("Invalid image digest")
        image = f"bridge-{service}:{release}@sha256:{digest}"
        if inspect(image) != release:
            raise ValueError(f"Wrong {service} revision")


def revision(image):
    return subprocess.check_output([
        "docker", "image", "inspect", "--format",
        '{{index .Config.Labels "org.opencontainers.image.revision"}}', image
    ], text=True).strip()


if __name__ == "__main__":
    from pathlib import Path
    import manifest

    manifest.verify(Path(os.environ["RELEASE_PUBLIC_KEY"]), Path(os.environ["RELEASE_MANIFEST"]))
    verify(os.environ["RELEASE"], revision)
    print("Local image revisions match manifest")
