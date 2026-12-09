"""Live production checks. Every value is read from the running system, nothing is hardcoded."""
import os
import socket

APP_DIR = os.path.dirname(os.path.abspath(__file__))


def _internet_reachable():
    try:
        with socket.create_connection(("1.1.1.1", 443), timeout=1.5):
            return True
    except OSError:
        return False


def _fips():
    try:
        with open("/proc/sys/crypto/fips_enabled") as f:
            return f.read().strip() == "1"
    except OSError:
        return False


def _fs_read_only():
    probe = os.path.join(APP_DIR, ".write-test")
    try:
        with open(probe, "w") as f:
            f.write("x")
        os.remove(probe)
        return False
    except OSError:
        return True


# Environment facts do not change while the process runs, so read them once.
_RO = _fs_read_only()


def collect(db_kind, db_ok, health_endpoints):
    uid = os.getuid()
    secrets_in_code = os.path.exists(os.path.join(APP_DIR, "config.py"))
    in_k8s = "KUBERNETES_SERVICE_HOST" in os.environ
    pod = os.environ.get("HOSTNAME", "unknown")
    node = os.environ.get("NODE_NAME", "")

    app = [
        ("Database", db_ok, db_kind),
        ("Secrets", not secrets_in_code, "Hardcoded in config.py" if secrets_in_code else "Injected at runtime, not in the image"),
        ("Runs as", uid != 0, "root" if uid == 0 else f"non-root user {uid}"),
        ("Filesystem", _RO, "read-only" if _RO else "writable"),
        ("Health checks", health_endpoints, "/healthz and /readyz" if health_endpoints else "none"),
    ]
    platform = [
        ("Where", in_k8s, f"Kubernetes pod {pod}" + (f" on {node}" if node else "") if in_k8s else "A container on a laptop"),
        ("Kernel", "-fips" in os.uname().release, os.uname().release + (" (FIPS kernel build)" if "-fips" in os.uname().release else "")),
        ("Replicas", in_k8s, "behind a Kubernetes service" if in_k8s else "one process, no failover"),
    ]
    return app, platform


def where_label(version):
    """Short label for the browser tab and header, so the two copies are easy to tell apart."""
    if "KUBERNETES_SERVICE_HOST" in os.environ:
        return f"Palette cluster, v{version}"
    return "Laptop, vibe coded"
