"""Local listener checks shared by ordinary and AOT PetClinic runs."""
import shutil
import socket
import subprocess


def check_port(port):
    if not shutil.which('lsof'):
        raise RuntimeError('Install lsof to verify the JVM listener')
    if not 1 <= port <= 65535:
        raise ValueError('Invalid TCP port')
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(('127.0.0.1', port))
        except OSError as exc:
            raise RuntimeError(f'Port {port} unavailable') from exc


def verify_listener(process, port):
    if process.poll() is not None:
        raise RuntimeError('JVM exited during readiness')
    try:
        listeners = subprocess.run(['lsof', '-nP', '-t', f'-iTCP:{port}', '-sTCP:LISTEN'],
                                   capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError('JVM listener inspection failed') from exc
    if (listeners.returncode or set(listeners.stdout.split()) != {str(process.pid)}
            or process.poll() is not None):
        raise RuntimeError(f'Cannot confirm JVM {process.pid} owns port {port}')
