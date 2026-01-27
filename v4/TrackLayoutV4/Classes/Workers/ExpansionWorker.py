from multiprocessing import Process, Queue
import traceback
from typing import Callable
from queue import Empty

from TrackLayoutV4.Classes.MCTSNode import MCTSNode
from TrackLayoutV4.Classes.Workers.Worker import Worker


class ExpansionWorker(Worker):
    def __init__(self, action: Callable[[MCTSNode], MCTSNode]):
        super().__init__(action, worker_type="Expansion")
    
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
                print(f"{self.type} received sentinel, exiting")
                break
            
            try:
                returned_item = self._action(item, *self._action_params)

                self._result_queue.put({
                    "node_id": item.node_id,
                    "node": returned_item,
                })
            except Exception as e:
                print(f"{self.type} error processing item:")
                print(traceback.format_exc())