"""Priority queue built on a binary min-heap (Python's heapq is not used).

Role in the app: the waiting queue. The most urgent patient is always at
index 0.

The heap is a complete binary tree stored in an array. For the item at index i:
    parent      = (i - 1) // 2
    left child  = 2 * i + 1
    right child = 2 * i + 2
Heap rule: no item may be smaller than its parent.
"""


class PriorityQueue:
    def __init__(self):
        self._heap = []   # raw storage only; the ordering logic is all below

    def __len__(self):
        return len(self._heap)

    def __iter__(self):
        """Items in array order (index 0, 1, 2, ...), not in sorted order."""
        return iter(self._heap)

    def insert(self, item):
        """Place the item in the last position, then move it up. O(log n)"""
        self._heap.append(item)
        self._sift_up(len(self._heap) - 1)

    def peek(self):
        """Return the most urgent item without removing it. O(1)"""
        return self._heap[0] if self._heap else None

    def extract_min(self):
        """Remove and return the most urgent item. O(log n)"""
        if not self._heap:
            raise IndexError("The queue is empty.")
        return self._remove_at(0)

    def find(self, matches):
        """Linear search: a heap is only ordered from parent to child. O(n)"""
        for item in self._heap:
            if matches(item):
                return item
        return None

    def remove(self, matches):
        """Remove the first matching item from anywhere in the heap. O(n)"""
        for index in range(len(self._heap)):
            if matches(self._heap[index]):
                return self._remove_at(index)
        return None

    def in_order(self):
        """Yield items from most to least urgent, leaving the heap intact.

        Works on a copy and extracts repeatedly (heap sort). O(n log n)
        """
        copy = PriorityQueue()
        copy._heap = self._heap[:]
        while len(copy) > 0:
            yield copy.extract_min()

    # ----- internal helpers -----

    def _remove_at(self, index):
        """Swap with the last item, drop it, then repair the heap."""
        last = len(self._heap) - 1
        self._swap(index, last)
        removed = self._heap.pop()
        if index < len(self._heap):
            # The moved item may be too small or too large for its new place.
            # At most one of these two calls will actually move it.
            self._sift_up(index)
            self._sift_down(index)
        return removed

    def _sift_up(self, index):
        while index > 0:
            parent = (index - 1) // 2
            if not self._heap[index] < self._heap[parent]:
                break
            self._swap(index, parent)
            index = parent

    def _sift_down(self, index):
        size = len(self._heap)
        while True:
            smallest = index
            for child in (2 * index + 1, 2 * index + 2):
                if child < size and self._heap[child] < self._heap[smallest]:
                    smallest = child
            if smallest == index:
                break
            self._swap(index, smallest)
            index = smallest

    def _swap(self, i, j):
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]
