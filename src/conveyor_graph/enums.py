"""Domain enums for belt conveyor graph models."""

from enum import Enum


class NodeTag(Enum):
    """Tags that identify the role of a node in the conveyor layout.

    A single node can carry multiple tags (e.g. a head pulley with a motor).
    """

    TAIL = "tail"
    HEAD = "head"
    FEED = "feed"
    DISCHARGE = "discharge"
    PULLEY = "pulley"
    TAKEUP = "takeup"
    MOTOR = "motor"
