class TaskRouter:

    def __init__(self):
        self.peers = {}

    def update_peer(self, host, port, cpu):
        self.peers[(host, port)] = cpu

    def select_peer(self):
        if not self.peers:
            raise RuntimeError("No available peers")

        return min(self.peers, key=self.peers.get)