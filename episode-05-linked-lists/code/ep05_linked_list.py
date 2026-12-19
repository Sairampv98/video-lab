"""Episode 5: linked lists. Nodes scattered across memory, chained by next links, plus collections.deque."""
from collections import deque
import timeit


class Node:
    def __init__(self, value, next_node=None):
        self.value = value      # the payload (coach cargo or data)
        self.next = next_node   # link to the next node, or None (NULL)


class LinkedList:
    def __init__(self):
        self.head = None

    def prepend(self, value):                   # O(1): insert at the front
        node = Node(value, self.head)           # point new node to old head FIRST
        self.head = node                        # then move head to new node
        return node

    def find(self, value):                      # O(n): must walk from head
        cur = self.head
        while cur is not None:
            if cur.value == value:
                return cur
            cur = cur.next
        return None

    def insert_after(self, prev_node, value):   # O(1) once prev_node is in hand
        if prev_node is None:
            raise ValueError("previous node cannot be None")
        node = Node(value, prev_node.next)      # hook the tail first so nothing is lost
        prev_node.next = node                   # then rewire prev_node to the new node
        return node

    def delete_value(self, value):              # O(n) to locate predecessor, O(1) to unlink
        cur = self.head
        prev = None
        while cur is not None:
            if cur.value == value:
                if prev is None:
                    self.head = cur.next
                else:
                    prev.next = cur.next
                return True
            prev = cur
            cur = cur.next
        return False

    def to_list(self):
        out, cur = [], self.head
        while cur is not None:
            out.append(cur.value)
            cur = cur.next
        return out


class DoublyNode:
    def __init__(self, value, prev_node=None, next_node=None):
        self.value = value
        self.prev = prev_node
        self.next = next_node


def run_demo():
    train = LinkedList()
    train.prepend("Guard")
    train.prepend("Sleeper")
    mail = train.prepend("Mail")
    print("initial:", train.to_list())          # ['Mail', 'Sleeper', 'Guard']

    train.insert_after(mail, "Dining")
    print("after insert:", train.to_list())     # ['Mail', 'Dining', 'Sleeper', 'Guard']

    train.delete_value("Sleeper")
    print("after delete:", train.to_list())     # ['Mail', 'Dining', 'Guard']

    # In everyday Python, collections.deque is a doubly-linked list of fixed blocks.
    line = deque(["Mail", "Sleeper", "Guard"])
    line.appendleft("Engine")
    print("deque:", list(line))


def run_benchmark(n=100_000):
    arr = list(range(n))
    head = None
    for i in range(n - 1, -1, -1):
        head = Node(i, head)

    def walk_to(h, idx):
        cur = h
        for _ in range(idx):
            cur = cur.next
        return cur.value

    t_prepend = timeit.timeit(lambda: Node(-1, head), number=100_000) / 100_000 * 1e6
    t_arr_front = timeit.timeit("arr.insert(0, -1); arr.pop(0)", globals={"arr": arr}, number=1000) / 1000 * 1e6
    t_arr_mid = timeit.timeit("arr[50000]", globals={"arr": arr}, number=100_000) / 100_000 * 1e6
    t_ll_mid = timeit.timeit("walk_to(head, 50000)", globals={"walk_to": walk_to, "head": head}, number=200) / 200 * 1e6

    print(f"n={n}: prepend_node={t_prepend:.3f} us | list.insert(0)+pop(0)={t_arr_front:.1f} us")
    print(f"n={n}: arr[50000]={t_arr_mid:.3f} us | walk_to(50000)={t_ll_mid:.1f} us")


if __name__ == "__main__":
    run_demo()
    run_benchmark()
