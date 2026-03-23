from multiprocessing import Process, Queue, Value
from typing import Callable, Any
from queue import Empty
import traceback

class Worker(Process):
    """Worker process that consumes tasks and emits results.

    Each instance reads work items from an input queue, applies the configured
    action callable, and writes structured outputs to the result queue.
    """
    def __init__(self, input_queue: Queue, output_queue: Queue, action: Callable, parameters: list[Any] | None = None):
        """Initialize and start a worker process.

        :param input_queue: Queue used to receive work items.
        :param output_queue: Queue used to publish completed task results.
        :param action: Callable executed for each queued work item.
        :param parameters: Optional extra positional parameters passed to ``action``.
        :type input_queue: Queue
        :type output_queue: Queue
        :type action: Callable
        :type parameters: list[Any] | None
        :returns: ``None``.
        :rtype: None
        """
        super().__init__()
        self.queue = input_queue
        self.result_queue = output_queue
        self.unclaimed_results = {}
        self.action_params = parameters if parameters is not None else []
        self.action = action
        self.daemon = True
        self._active_workers = Value('i', 0)  # Shared integer count
        self.start()

    @property
    def active_workers(self) -> int:
        """Get the active worker count from shared memory.

        :returns: Current active-worker count.
        :rtype: int
        """
        return self._active_workers.value
    
    @active_workers.setter
    def active_workers(self, value: int) -> None:
        """Set the active worker count in shared memory.

        :param value: New active-worker count.
        :type value: int
        :returns: ``None``.
        :rtype: None
        """
        self._active_workers.value = value
    
    def run(self) -> None:
        """Execute the worker event loop until shutdown.

        Pulls tasks from the input queue, invokes the configured action, and
        pushes completed results to the output queue.

        :returns: ``None``.
        :rtype: None
        """
        # Start profiling with cProfile
        # profiler = cProfile.Profile()
        # profiler.enable()
        
        try:
            while True:
                try:
                    item = self.queue.get(timeout=1)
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
                    result = self.action(item, *self.action_params)

                    self.result_queue.put({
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
            # prof_path = f'ProfilerResults/Modified/worker_{self.type}_{os.getpid()}.prof'
            # profiler.dump_stats(prof_path)
            # print(f"{self.type} profile saved to {prof_path}", flush=True)
            # print(traceback.format_exc(), flush=True)
            self.active_workers -= 1

    def get_result(self):
        """Fetch one completed result and update worker counters.

        :returns: Next available result object from the result queue.
        :rtype: Any
        """
        result = self.result_queue.get()
        self.active_workers -= 1
        return result

    def shutdown(self) -> None:
        """Gracefully shut down the worker process.

        :returns: ``None``.
        :rtype: None
        """
        self.queue.put(None)
        self.join(timeout=2)
        if self.is_alive():
            self.terminate()