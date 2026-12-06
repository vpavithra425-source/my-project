import asyncio
import pytest

from broker.queue import TaskQueue


@pytest.mark.asyncio
async def test_add_and_get_task():
    queue = TaskQueue()

    await queue.add_task("MeshWeaver Task")

    result = await queue.get_task()

    assert result == "MeshWeaver Task"


@pytest.mark.asyncio
async def test_task_done():
    queue = TaskQueue()

    await queue.add_task("Test Task")

    task = await queue.get_task()

    assert task == "Test Task"

    queue.task_done()

    await asyncio.wait_for(queue.wait_until_empty(), timeout=2)


@pytest.mark.asyncio
async def test_multiple_tasks():
    queue = TaskQueue()

    await queue.add_task("Task 1")
    await queue.add_task("Task 2")

    first = await queue.get_task()
    second = await queue.get_task()

    assert first == "Task 1"
    assert second == "Task 2"

    queue.task_done()
    queue.task_done()

    await asyncio.wait_for(queue.wait_until_empty(), timeout=2)


@pytest.mark.asyncio
async def test_reject_none_task():
    queue = TaskQueue()

    with pytest.raises(ValueError, match="Task cannot be None"):
        await queue.add_task(None)


@pytest.mark.asyncio
async def test_reject_empty_task():
    queue = TaskQueue()

    with pytest.raises(ValueError, match="Task cannot be empty"):
        await queue.add_task("")


@pytest.mark.asyncio
async def test_reject_whitespace_task():
    queue = TaskQueue()

    with pytest.raises(ValueError, match="Task cannot be empty"):
        await queue.add_task("   ")