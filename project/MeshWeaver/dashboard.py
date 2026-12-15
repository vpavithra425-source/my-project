"""
MeshWeaver Control Center
Run from the MeshWeaver project folder:
    python dashboard.py --host 127.0.0.1 --port 9999 --dashboard-port 8080
"""
import argparse
import asyncio
import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from gossip import GossipNode


BASE_DIR = Path(__file__).resolve().parent
HTML_FILE = BASE_DIR / "dashboard.html"

class Runtime:
    def __init__(self, host, port, peers):
        self.host = host
        self.port = port
        self.peers = peers
        self.loop = asyncio.new_event_loop()
        self.node = None
        self.transport = None
        self.ready = threading.Event()
        self.error = None
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        asyncio.set_event_loop(self.loop)
        async def boot():
            self.transport, self.node = await self.loop.create_datagram_endpoint(
                lambda: GossipNode(self.host, self.port, self.peers),
                local_addr=(self.host, self.port),
            )
            self.ready.set()
        try:
            self.loop.run_until_complete(boot())
            self.loop.run_forever()
        except Exception as exc:
            self.error = str(exc)
            self.ready.set()
        finally:
            if self.transport:
                self.transport.close()
            self.loop.close()

    def start(self):
        self.thread.start()
        if not self.ready.wait(10):
            raise RuntimeError("MeshWeaver node did not start within 10 seconds.")
        if self.error:
            raise RuntimeError(self.error)

    def snapshot(self):
        node = self.node
        if node is None:
            return {"connected": False, "error": self.error}
        now = time.monotonic()
        health = node.heartbeat_manager.health_monitor.get_all_states(now)
        peers = []
        for peer_id, raw in list(node.known_peers.items()):
            raw = raw if isinstance(raw, dict) else {}
            state = health.get(peer_id, "UNKNOWN")
            peers.append({
                "id": peer_id,
                "host": raw.get("host", peer_id.rsplit(":", 1)[0] if ":" in peer_id else "—"),
                "port": raw.get("port"),
                "state": state,
                "cpu": raw.get("cpu_percent"),
                "ram": raw.get("ram_information", raw.get("ram", {})),
                "is_local": False,
            })
        peers.insert(0, {
            "id": node.peer_id, "host": node.host, "port": node.port,
            "state": "LOCAL", "cpu": node.cpu_percent,
            "ram": node.ram_information, "is_local": True,
        })
        tasks = []
        for task_id, task in list(node.task_tracker.tasks.items()):
            item = dict(task)
            result = node.task_results.get(task_id)
            item["result"] = result.get("result") if isinstance(result, dict) else None
            tasks.append(item)
        counts = {key: 0 for key in ("PENDING", "RUNNING", "COMPLETED", "FAILED")}
        for task in tasks:
            if task.get("status") in counts:
                counts[task["status"]] += 1
        events = []
        for event in list(getattr(node.task_router, "routing_events", []))[-30:]:
            events.append({"kind": "ROUTING", "detail": str(event)})
        for event in list(getattr(node, "offline_task_events", []))[-30:]:
            events.append({"kind": "RECOVERY", "detail": str(event)})
        events.reverse()
        return {
            "connected": True,
            "node_id": node.peer_id,
            "uptime_label": "RUNNING",
            "peers": peers,
            "tasks": tasks[-100:][::-1],
            "counts": counts,
            "total_peers": len(peers),
            "remote_peers": len(peers) - 1,
            "events": events[:30],
            "cpu": node.cpu_percent,
            "ram": node.ram_information,
            "timestamp": time.time(),
        }

    def submit(self, payload):
        operation = payload.get("operation")
        arguments = payload.get("arguments")
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError("Choose a valid operation.")
        if not isinstance(arguments, list):
            raise ValueError("Arguments must be a JSON array, for example [12, 4].")
        task_id = "mw-" + uuid.uuid4().hex[:10]
        result_box = {}
        done = threading.Event()
        def dispatch():
            try:
                result_box["value"] = self.node.submit_task(
                    task_id=task_id,
                    operation=operation,
                    arguments=arguments,
                    idempotent=bool(payload.get("idempotent", True)),
                    max_retries=1,
                )
            except Exception as exc:
                result_box["error"] = str(exc)
            finally:
                done.set()
        self.loop.call_soon_threadsafe(dispatch)
        if not done.wait(5):
            raise RuntimeError("Task dispatch timed out.")
        if result_box.get("error"):
            raise RuntimeError(result_box["error"])
        if result_box.get("value") is None:
            raise RuntimeError("No eligible ALIVE worker peer is available. Start another MeshWeaver node first.")
        return {"task_id": task_id, "assignment": result_box["value"]}


def make_handler(runtime):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            return
        def _send(self, status, body, content_type="application/json; charset=utf-8"):
            data = body if isinstance(body, bytes) else (
                json.dumps(body, default=str).encode("utf-8")
            )
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/":
                try:
                    self._send(200, HTML_FILE.read_bytes(), "text/html; charset=utf-8")
                except OSError:
                    self._send(500, b"dashboard.html not found", "text/plain")
            elif path == "/api/status":
                self._send(200, runtime.snapshot())
            else:
                self._send(404, {"error": "Not found"})
        def do_POST(self):
            if urlparse(self.path).path != "/api/tasks":
                self._send(404, {"error": "Not found"})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if size <= 0 or size > 8192:
                    raise ValueError("Invalid request size.")
                payload = json.loads(self.rfile.read(size))
                self._send(202, runtime.submit(payload))
            except (ValueError, TypeError, json.JSONDecodeError, RuntimeError) as exc:
                self._send(400, {"error": str(exc)})
    return Handler


def parse_peers(values):
    peers = []
    for value in values:
        host, sep, port = value.rpartition(":")
        if not sep or not host:
            raise argparse.ArgumentTypeError("Peers must use HOST:PORT.")
        peers.append({"host": host, "port": int(port)})
    return peers


def main():
    parser = argparse.ArgumentParser(description="MeshWeaver live dashboard")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9999, help="MeshWeaver UDP port")
    parser.add_argument("--peers", nargs="*", default=[], help="Seed peers as HOST:PORT")
    parser.add_argument("--dashboard-host", default="127.0.0.1")
    parser.add_argument("--dashboard-port", type=int, default=8080)
    args = parser.parse_args()
    runtime = Runtime(args.host, args.port, parse_peers(args.peers))
    runtime.start()
    server = ThreadingHTTPServer(
        (args.dashboard_host, args.dashboard_port), make_handler(runtime)
    )
    print(f"\nMeshWeaver node: {args.host}:{args.port}")
    print(f"Dashboard: http://{args.dashboard_host}:{args.dashboard_port}")
    print("Press Ctrl+C to stop both services.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping MeshWeaver dashboard...")
    finally:
        server.shutdown()
        server.server_close()
        runtime.loop.call_soon_threadsafe(runtime.loop.stop)
        runtime.thread.join(timeout=3)


if __name__ == "__main__":
    main()
