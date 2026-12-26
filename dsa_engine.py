"""
dsa_engine.py
Basic Data Structures & Algorithms (DSA) for the Smart AI Alarm Clock.
Clearly implements:
  1. Sorting (merge/timsort wrapper + explicit bubble/insertion sort for learning)
  2. Binary Search (find next upcoming alarm & insertion position)
  3. Hash Map / Dictionary (O(1) lookup for alarm metadata, snooze counts, history)
  4. Queue (FIFO - upcoming alarms to trigger)
  5. Stack (LIFO - recently snoozed/missed alarms)
"""

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import uuid


@dataclass
class Alarm:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    label: str = "Morning Wake-Up"
    time_str: str = "07:00"          # 24-hour format "HH:MM"
    enabled: bool = True
    priority: int = 2                # 1 = Low, 2 = Medium, 3 = High
    activity: str = "Hands Up Hold"  # "Hands Up Hold" | "Jumping/Arm Raises"
    hold_seconds: int = 5
    snooze_count: int = 0

    def to_minutes(self) -> int:
        """Convert 'HH:MM' into total minutes since midnight (0..1439)."""
        hours, mins = map(int, self.time_str.split(":"))
        return hours * 60 + mins


# ---------------------------------------------------------------------------
# 1. SORTING (Insertion Sort - easy to understand and explain in viva)
# ---------------------------------------------------------------------------
def sort_alarms_by_time(alarms: List[Alarm]) -> List[Alarm]:
    """Return a new list of alarms sorted ascending by (time, -priority)."""
    arr = list(alarms)
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and (
            arr[j].to_minutes() > key.to_minutes()
            or (
                arr[j].to_minutes() == key.to_minutes()
                and arr[j].priority < key.priority
            )
        ):
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key
    return arr


# ---------------------------------------------------------------------------
# 2. BINARY SEARCH (on sorted alarms)
# ---------------------------------------------------------------------------
def binary_search_next_alarm(sorted_alarms: List[Alarm], current_minutes: int) -> Tuple[Optional[Alarm], int]:
    """
    Find the first enabled alarm at or after `current_minutes`.
    Returns (alarm, index_checked_steps) so the UI can show how fast Binary Search is.
    If none is left today, wraps around to the earliest enabled alarm tomorrow.
    """
    enabled = [a for a in sorted_alarms if a.enabled]
    if not enabled:
        return None, 0

    low, high = 0, len(enabled) - 1
    result_idx = -1
    steps = 0

    while low <= high:
        steps += 1
        mid = (low + high) // 2
        if enabled[mid].to_minutes() >= current_minutes:
            result_idx = mid
            high = mid - 1  # look for an even earlier match on the left
        else:
            low = mid + 1

    if result_idx != -1:
        return enabled[result_idx], steps
    return enabled[0], steps  # wrap around to tomorrow's first alarm


def binary_search_insert_position(sorted_alarms: List[Alarm], target_minutes: int) -> int:
    """Find the sorted index where a new alarm time should be inserted."""
    low, high = 0, len(sorted_alarms)
    while low < high:
        mid = (low + high) // 2
        if sorted_alarms[mid].to_minutes() < target_minutes:
            low = mid + 1
        else:
            high = mid
    return low


# ---------------------------------------------------------------------------
# 3. HASH MAP + QUEUE + STACK MANAGER
# ---------------------------------------------------------------------------
class AlarmManager:
    def __init__(self) -> None:
        self.alarm_map: Dict[str, Alarm] = {}          # Hash Map: id -> Alarm (O(1))
        self.upcoming_queue: deque[str] = deque()      # Queue (FIFO): alarm IDs
        self.snooze_stack: List[dict] = []             # Stack (LIFO): snoozed/missed log
        self.completion_history: List[dict] = []       # Past wake-up records for AI

    def add_alarm(self, alarm: Alarm) -> Alarm:
        self.alarm_map[alarm.id] = alarm
        self.rebuild_queue()
        return alarm

    def remove_alarm(self, alarm_id: str) -> None:
        if alarm_id in self.alarm_map:
            del self.alarm_map[alarm_id]
            self.rebuild_queue()

    def get_sorted_alarms(self) -> List[Alarm]:
        return sort_alarms_by_time(list(self.alarm_map.values()))

    def rebuild_queue(self) -> None:
        """Keep the FIFO upcoming queue synced with sorted enabled alarms."""
        self.upcoming_queue.clear()
        for alarm in self.get_sorted_alarms():
            if alarm.enabled:
                self.upcoming_queue.append(alarm.id)

    def record_snooze(self, alarm_id: str, reason: str = "User snoozed") -> None:
        if alarm_id in self.alarm_map:
            alarm = self.alarm_map[alarm_id]
            alarm.snooze_count += 1
            self.snooze_stack.append(
                {
                    "alarm_id": alarm.id,
                    "label": alarm.label,
                    "time_str": alarm.time_str,
                    "reason": reason,
                    "snooze_num": alarm.snooze_count,
                }
            )

    def pop_last_snooze(self) -> Optional[dict]:
        """LIFO pop from snooze stack."""
        if self.snooze_stack:
            return self.snooze_stack.pop()
        return None

    def record_completion(self, alarm_id: str, activity: str, seconds_taken: float) -> None:
        alarm = self.alarm_map.get(alarm_id)
        if not alarm:
            return
        self.completion_history.append(
            {
                "alarm_id": alarm.id,
                "label": alarm.label,
                "time_str": alarm.time_str,
                "hour": int(alarm.time_str.split(":")[0]),
                "snooze_count": alarm.snooze_count,
                "activity": activity,
                "seconds_taken": round(seconds_taken, 1),
            }
        )
