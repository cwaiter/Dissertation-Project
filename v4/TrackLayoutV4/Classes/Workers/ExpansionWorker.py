from multiprocessing import Process, Queue
import traceback
from typing import Callable
from queue import Empty

from TrackLayoutV4.Classes.MCTSNode import MCTSNode
from TrackLayoutV4.Classes.Workers.Worker import Worker


class ExpansionWorker(Worker):
    def __init__(self, input_queue: Queue, output_queue: Queue, action: Callable[[MCTSNode], dict]):
        super().__init__(input_queue, output_queue, action, worker_type="Expansion")