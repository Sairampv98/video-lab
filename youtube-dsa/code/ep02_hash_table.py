class HashTable:
    def __init__(self, size=11):
        self.hooks = [[] for _ in range(size)]

    def _hook(self, key):
        h = 0
        for ch in key:
            h = (h * 31 + ord(ch)) % len(self.hooks)
        return h

    def put(self, key, value):
        hook = self.hooks[self._hook(key)]
        for i, (k, _) in enumerate(hook):
            if k == key:
                hook[i] = (key, value)
                return
        hook.append((key, value))

    def get(self, key):
        for k, v in self.hooks[self._hook(key)]:
            if k == key:
                return v
        raise KeyError(key)


if __name__ == "__main__":
    t = HashTable()
    for name in ["SAI", "RAVI", "ANU", "MEERA", "DEV", "ASHA", "ISA"]:
        t.put(name, "bag of " + name)
    print(t.get("ASHA"), t._hook("SAI"), t._hook("ISA"))
    print(HashTable(10)._hook("SAI"), HashTable(10)._hook("ISA"))
