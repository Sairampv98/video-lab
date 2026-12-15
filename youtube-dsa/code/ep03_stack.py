PAIRS = {")": "(", "]": "[", "}": "{"}

def brackets_ok(text):
    plates = []
    for ch in text:
        if ch in "([{":
            plates.append(ch)                  # push
        elif ch in PAIRS:
            if not plates or plates.pop() != PAIRS[ch]:   # pop
                return False
    return not plates


PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2}

def apply(nums, op):
    b, a = nums.pop(), nums.pop()
    nums.append({"+": a + b, "-": a - b, "*": a * b, "/": a / b}[op])

def evaluate(tokens):
    nums, ops = [], []
    for t in tokens:
        if t.isdigit():
            nums.append(int(t))
        elif t == "(":
            ops.append(t)
        elif t == ")":
            while ops[-1] != "(":
                apply(nums, ops.pop())
            ops.pop()                          # throw away the "("
        else:
            while ops and ops[-1] != "(" and PRECEDENCE[ops[-1]] >= PRECEDENCE[t]:
                apply(nums, ops.pop())
            ops.append(t)
    while ops:
        apply(nums, ops.pop())
    return nums[0]


if __name__ == "__main__":
    print(brackets_ok("{[()]()}"), brackets_ok("(]"), brackets_ok("(("))
    print(evaluate("2 + 3 * 4".split()), evaluate("( 2 + 3 ) * 4".split()))
