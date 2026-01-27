from multiprocessing import Process, Queue
from typing import Callable
from queue import Empty

from TrackLayoutV4.Classes.MCTSNode import MCTSNode
from TrackLayoutV4.Classes.Workers.Worker import Worker


class SimulationWorker(Worker):
    def __init__(self, action: Callable[[list[str], tuple[float, float, float, float], bool], MCTSNode], parameters: list = [[list[str], tuple[float, float, float, float], bool]]):
        super().__init__(action, parameters, "Simulation")