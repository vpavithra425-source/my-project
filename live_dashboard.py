import time
import psutil

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.tree import Tree
from rich.columns import Columns
from rich.layout import Layout

from dashboard_data import peers, tasks, network
from task_router import TaskRouter

console = Console()

router=TaskRouter()


def create_dashboard():

    # Peer status table
    peer_table = Table(title="Peer Status")
    peer_table.add_column("Peer")
    peer_table.add_column("Status")
    peer_table.add_column("CPU")
    peer_table.add_column("RAM")

    for name, info in peers.items():
        color = "green" if info["status"] == "Active" else "red"

        peer_table.add_row(
            name,
            f"[{color}]{info['status']}[/{color}]",
            f"{info['cpu']}%",
            f"{info['ram']}%"
        )

# Task routing information
    for name, info in peers.items():
        if info["status"] == "Active":
            router.update_peer(
                info["host"],
                info["port"],
                info["cpu"]
            )

    routing_message = "No available peers"

    try:
        selected_peer = router.select_peer()
        routing_message = (
            f"Selected Peer: {selected_peer[0]}:{selected_peer[1]}"
        )
    except RuntimeError:
        pass

    routing_panel = Panel(
        routing_message,
        title="Task Routing"
    )
        # Task status table
    task_table = Table(title="Task Execution")
    task_table.add_column("Task ID")
    task_table.add_column("Peer")
    task_table.add_column("Status")

    for task in tasks:
        status = task["status"]

        if status == "Completed":
            color = "green"
        elif status == "Running":
            color = "yellow"
        elif status == "Failed":
            color = "red"
        else:
            color = "white"

        task_table.add_row(
            task["id"],
            task["peer"],
            f"[{color}]{status}[/{color}]"
        )

    # Network topology
    tree = Tree("[bold cyan]MeshWeaver Network[/bold cyan]")

    for peer, connections in network.items():
        peer_branch = tree.add(f"[cyan]{peer}[/cyan]")

        for connected_peer in connections:
            peer_branch.add(f"[green]{connected_peer}[/green]")

    # Local CPU and RAM monitoring
    cpu = psutil.cpu_percent(interval=None)
    ram = psutil.virtual_memory().percent

    system_panel = Panel(
        f"CPU Usage: {cpu}%\nRAM Usage: {ram}%",
        title="Local System Monitoring"
    )

    # Network summary
    active = sum(
        1 for p in peers.values()
        if p["status"] == "Active"
    )

    failed = len(peers) - active

    summary = Panel(
        f"[green]Active Peers: {active}[/green]  "
        f"[red]Failed Peers: {failed}[/red]\n"
        f"Total Tasks: {len(tasks)}",
        title="Network Summary"
    )

    layout = Layout()

    layout.split_column(
    Layout(summary, size=4),
    Layout(routing_panel, size=3),
    Layout(Columns([peer_table, task_table]), ratio=2),
    Layout(Columns([tree, system_panel]), ratio=1)
)

    return layout


def main():

    console.print("[bold cyan]MESHWEAVER LIVE DASHBOARD[/bold cyan]")

    try:
        with Live(
            create_dashboard(),
            console=console,
            refresh_per_second=2,
            screen=True
        ) as live:

            while True:
                live.update(create_dashboard())
                time.sleep(2)

    except KeyboardInterrupt:
        console.print("Dashboard stopped.")


if __name__ == "__main__":
    main()