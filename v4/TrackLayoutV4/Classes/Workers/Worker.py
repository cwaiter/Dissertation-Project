from multiprocessing import Process, Queue, Value
from typing import Callable, Any
from queue import Empty
import traceback

from TrackLayoutV4.Classes.MCTSNode import MCTSNode


class Worker(Process):
    def __init__(self, action: Callable, parameters: list[Any] | None = None, worker_type: str = "Worker"):
        super().__init__()
        self._queue = Queue()
        self._result_queue = Queue()
        self._unclaimed_results = {}
        self._action_params = parameters if parameters is not None else []
        self._action = action
        self.type = worker_type
        self.daemon = True
        self._occupied = Value('i', 0)  # Shared integer (0=False, 1=True)
        self.start()

    @property
    def occupied(self) -> bool:
        """Get the occupied state from shared memory"""
        return bool(self._occupied.value)
    
    @occupied.setter
    def occupied(self, value: bool) -> None:
        """Set the occupied state in shared memory"""
        self._occupied.value = int(value)

    def run(self):
        while True:
            try:
                item = self._queue.get(timeout=1)
                if item is None:
                    print(f"{self.type} shutting down...", flush=True)
                    break
                task_id = item[1]
                item = item[0]
            except Empty:
                continue
            except Exception:
                print(f"{self.type} error getting item:", flush=True)
                print(traceback.format_exc(), flush=True)
                continue

            try:
                self.occupied = True
                result = self._action(item, *self._action_params)

                self._result_queue.put({
                    "task_id": task_id,
                    "node": result,
                })
            except Exception:
                print(f"{self.type} error processing item:", flush=True)
                print(traceback.format_exc(), flush=True)
    
    def get_result(self) -> tuple[MCTSNode, str]:
        while True:
            try:
                result = self._result_queue.get()
                break
            except Empty:
                continue

        self.occupied = False
        return result
    
    def add_task(self, node: MCTSNode, task_id: str) -> None:
        self._queue.put((node, task_id))
    
    def shutdown(self) -> None:
        """Gracefully shutdown the worker process"""
        self._queue.put(None)
        self.join(timeout=2)
        if self.is_alive():
            self.terminate()