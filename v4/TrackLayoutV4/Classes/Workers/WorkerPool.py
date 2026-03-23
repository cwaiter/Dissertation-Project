from multiprocessing import Queue
from typing import Callable, Any
from queue import Empty
from Classes.Workers.Worker import Worker


class WorkerPool:
    """Manage a pool of background worker processes.

    The pool accepts tasks, tracks active work count, and provides blocking and
    non-blocking result retrieval helpers.
    """
    
    def __init__(self, num_workers: int, action: Callable, pool_name: str, parameters: list[Any] | None = None):
        """Create and start worker processes for this pool.

        :param num_workers: Number of worker processes to create.
        :param action: Callable each worker executes per task.
        :param pool_name: Human-readable pool label for logs.
        :param parameters: Optional extra positional args passed to ``action``.
        :type num_workers: int
        :type action: Callable
        :type pool_name: str
        :type parameters: list[Any] | None
        :returns: ``None``.
        :rtype: None
        """
        self.input_queue = Queue()
        self.output_queue = Queue()
        self.workers: list[Worker] = []
        self.num_workers = num_workers
        self.active_count = 0
        self.pool_name = pool_name

        for _ in range(num_workers):
            worker = Worker(self.input_queue, self.output_queue, action, parameters)
            self.workers.append(worker)
    
    def add_task(self, task, task_id: str) -> None:
        """
        Add a task to the input queue and increment the active worker count.

        :param task: The task to be processed by a worker.
        :type task: Any
        :param task_id: A unique identifier for the task, used for tracking results.
        :type task_id: str
        :returns: ``None``.
        :rtype: None
        """
        self.input_queue.put((task, task_id))
        self.active_count += 1
    
    def get_result(self) -> Any:
        """
        Get a result from the output queue and decrement the active worker count.

        :returns: The result from the output queue.
        :rtype: Any
        """
        result = self.output_queue.get()
        self.active_count -= 1
        return result

    def try_get_result(self) -> Any | None:
        """
        Try to get a result from the output queue without blocking. If no result is available, return None.

        :returns: The result from the output queue or ``None``.
        :rtype: Any | None
        """
        try:
            result = self.output_queue.get_nowait()
        except Empty:
            return None
        self.active_count -= 1
        return result
    
    def batch_get_results(self, max_results: int | None = None) -> list:
        """
        Get multiple results from the output queue.

        :param max_results: The maximum number of results to retrieve.
        :type max_results: int | None
        :returns: A list of results from the output queue.
        :rtype: list
        """
        results = []
        limit = max_results if max_results is not None else self.active_count
        
        for _ in range(limit):
            if self.active_count == 0:
                break
            result = self.output_queue.get()
            results.append(result)
            self.active_count -= 1
        
        return results
    
    @property
    def fully_occupied(self) -> bool:
        """
        Check if all workers are currently occupied with tasks.

        :returns: ``True`` if all workers are occupied, otherwise ``False``.
        :rtype: bool
        """
        return self.active_count == self.num_workers
    
    @property
    def has_results(self) -> bool:
        """
        Check if there are results available without blocking.

        :returns: ``True`` if there are results available, otherwise ``False``.
        :rtype: bool
        """
        return not self.output_queue.empty()
    
    def shutdown(self) -> None:
        """
        Gracefully shut down all worker processes by sending a termination signal and waiting for them to finish.

        :returns: ``None``.
        :rtype: None
        """
        print(f"\nShutting down {self.pool_name} pool...")

        for _ in range(self.num_workers):
            self.input_queue.put(None)
        
        for worker in self.workers:
            worker.join(timeout=2)
            if worker.is_alive():
                worker.terminate()
