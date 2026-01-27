from multiprocessing import Process, Queue
import traceback
from typing import Callable
from queue import Empty

from TrackLayoutV4.Classes.MCTSNode import MCTSNode
from TrackLayoutV4.Classes.Workers.Worker import Worker


class ExpansionWorker(Worker):
    def __init__(self, action: Callable[[MCTSNode], MCTSNode]):
        super().__init__(action, worker_type="Expansion")