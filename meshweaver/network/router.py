class TaskRouter:

    def __init__(self):
        self.peers = {}

    def update_peer(self, host, port, cpu):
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