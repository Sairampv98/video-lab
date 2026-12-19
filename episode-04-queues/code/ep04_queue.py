"""Episode 4: queues. A fixed ring of chairs (a circular buffer), plus the everyday way with collections.deque."""
from collections import deque


class RingQueue:
    def __init__(self, chairs):
        self.chairs = [None] * chairs     # the waiting room
        self.head = 0                     # "now serving": the oldest person
        self.count = 0                    # how many are waiting

    def join(self, person):               # enqueue, at the back
        if self.count == len(self.chairs):
            raise OverflowError("waiting room full")
        tail = (self.head + self.count) % len(self.chairs)   # next free chair, wrapping round
        self.chairs[tail] = person
        self.count += 1

    def serve(self):                      # dequeue, from the front
        if self.count == 0:
            raise IndexError("nobody waiting")
        person = self.chairs[self.head]
        self.chairs[self.head] = None
        self.head = (self.head + 1) % len(self.chairs)
        self.count -= 1
        return person

    def __len__(self):
        return self.count


if __name__ == "__main__":
    q = RingQueue(5)
    for name in ["Asha", "Ravi", "Meena"]:
        q.join(name)
    print("served", q.serve())                       # Asha
    for name in ["Kiran", "Farah", "Joseph"]:        # Joseph wraps round to chair 0
        q.join(name)
    print("chairs", q.chairs, "head", q.head, "count", len(q))
    try:
        q.join("Lata")
    except OverflowError as e:
        print("Lata:", e)
    print("served", q.serve(), q.serve())            # Ravi Meena
    print("chairs", q.chairs, "head", q.head, "count", len(q))

    # In real Python code, use deque: append joins at the back, popleft serves the front.
    line = deque(["Asha", "Ravi"])
    line.append("Meena")
    print("deque serves", line.popleft(), "then", list(line))
