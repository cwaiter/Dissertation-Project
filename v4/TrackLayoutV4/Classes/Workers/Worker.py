from multiprocessing import Process, Queue, Value
from typing import Callable, Any
from queue import Empty
import traceback

class Worker(Process):
    """
    A worker process for handling tasks in a parallel processing setup.
    """
    def __init__(self, input_queue: Queue, output_queue: Queue, action: Callable, parameters: list[Any] | None = None):
        super().__init__()
        self._queue = input_queue
        self._result_queue = output_queue
        self._unclaimed_results = {}
        self._action_params = parameters if parameters is not None else []
        self._action = action
        self.daemon = True
        self._active_workers = Value('i', 0)  # Shared integer count
        self.start()

    @property
    def active_workers(self) -> int:
        """Get the active worker count from shared memory"""
        return self._active_workers.value
    
    @active_workers.setter
    def active_workers(self, value: int) -> None:
        """Set the active worker count in shared memory"""
        self._active_workers.value = value
    
    def run(self) -> None:
        """
        The main execution loop for the worker process.
        """
        # Start profiling with cProfile
        # profiler = cProfile.Profile()
        # profiler.enable()
        
        try:
            while True:
                try:
                    item = self._queue.get(timeout=1)
                    if item is None:
                        break
                    self.active_workers += 1
                    task_id = item[1]
                    item = item[0]
                except Empty:
                    continue
                except Exception:
                    print(f"{self.type} error getting item:", flush=True)
                    print(traceback.format_exc(), flush=True)
                    continue

                try:
                    result = self._action(item, *self._action_params)

                    self._result_queue.put({
                        "task_id": task_id,
                        "result": result,
                    })
                    # Keep active_workers high; main thread will decrement after retrieving
                except Exception:
                    print(f"{self.type} error processing item:", flush=True)
                    print(traceback.format_exc(), flush=True)
                    self.active_workers -= 1
        finally:
            # Stop profiling and save results
            # profiler.disable()
            # prof_path = f'TrackLayoutV4/ProfilerResults/Modified/worker_{self.type}_{os.getpid()}.prof'
            # profiler.dump_stats(prof_path)
            # print(f"{self.type} profile saved to {prof_path}", flush=True)
            # print(traceback.format_exc(), flush=True)
            self.active_workers -= 1

    def get_result(self):
        """Get a result from the queue and decrement ``active_workers`` count"""
        result = self._result_queue.get()
        self.active_workers -= 1
        return result

    def shutdown(self) -> None:
        """Gracefully shutdown the worker process"""
        self._queue.put(None)
        self.join(timeout=2)
        if self.is_alive():
            self.terminate()