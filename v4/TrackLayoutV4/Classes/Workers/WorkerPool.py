from multiprocessing import Queue
from typing import Callable, Any
from queue import Empty
from TrackLayoutV4.Classes.Workers.Worker import Worker


class WorkerPool:
    """Manages a pool of workers. Idea taken from WU-UCT GitHub repository."""
    
    def __init__(self, worker_class: type, num_workers: int, action: Callable, parameters: list[Any] | None = None):
        self.input_queue = Queue()
        self.output_queue = Queue()
        self.workers: list[Worker] = []
        self.num_workers = num_workers
        self.active_count = 0
        
        for _ in range(num_workers):
            if parameters is None:
                worker = worker_class(self.input_queue, self.output_queue, action)
            else:
                worker = worker_class(self.input_queue, self.output_queue, action, parameters)
            self.workers.append(worker)
    
    def add_task(self, task, task_id: str) -> None:
        self.input_queue.put((task, task_id))
        self.active_count += 1
    
    def get_result(self):
        result = self.output_queue.get()
        self.active_count -= 1
        return result

    def try_get_result(self):
        try:
            result = self.output_queue.get_nowait()
        except Empty:
            return None
        self.active_count -= 1
        return result
    
    def batch_get_results(self, max_results: int = None) -> list:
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
        return self.active_count == self.num_workers
    
    @property
    def has_results(self) -> bool:
        """Check if there are results available without blocking."""
        return not self.output_queue.empty()
    
    def shutdown(self) -> None:
        print(f"Shutting down {self.workers[0].__class__.__name__} pool...")
        for _ in range(self.num_workers):
            self.input_queue.put(None)
        for worker in self.workers:
            worker.join(timeout=2)
            if worker.is_alive():
                worker.terminate()
