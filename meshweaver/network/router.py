class TaskRouter:

    def __init__(self):
        self.peers = {}

    def update_peer(self, host, port, cpu):
        if not isinstance(cpu, (int, float)) or isinstance(cpu, bool):
            raise ValueError("CPU usage must be a number")

        if not 0 <= cpu <= 100:
            raise ValueError("CPU usage must be between 0 and 100")

        self.peers[(host, port)] = cpu

    def remove_peer(self, host, port):
        peer = (host, port)

        if peer in self.peers:
            del self.peers[peer]
            return True

        return False

    def select_peer(self):
        if not self.peers:
            raise RuntimeError("No available peers")

        return min(self.peers, key=self.peers.get)