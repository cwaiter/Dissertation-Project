from multiprocessing import Process, Queue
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
        self.start()

    def run(self):
        while True:
            try:
                item : MCTSNode = self._queue.get(timeout=1)
            except Empty:
                continue
            except Exception as e:
                print(f"{self.type} error getting item:")
                print(traceback.format_exc())
                continue
            
            if item is None:
                print(f"{self.type} {self.name} received sentinel, exiting")
                break
            
            try:
                item = self._action(item, *self._action_params)

                self._result_queue.put({
                    "node_id": item.node_id,
                    "node": item,
                })
            except Exception as e:
                print(f"{self.type} error processing item:")
                print(traceback.format_exc())
    
    def get_result(self, node_id: str) -> MCTSNode:
        # Check if we already have this result cached
        if node_id in self._unclaimed_results:
            return self._unclaimed_results.pop(node_id)

        # Take in results until we find the one we want, caching others
        while True:
            result = self._result_queue.get(timeout=10)
            if result["node_id"] == node_id:
                return result["node"]
            self._unclaimed_results[result["node_id"]] = result["node"]
    
    def add_task(self, node: MCTSNode) -> None:
        self._queue.put(node)