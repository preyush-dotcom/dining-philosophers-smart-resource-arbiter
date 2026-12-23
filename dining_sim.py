"""Dining Philosophers simulator: NAIVE, ORDERED, ASYMMETRIC and WAITER strategies."""
from dataclasses import dataclass, field
import sys
STRATEGIES = ["NAIVE", "ORDERED", "ASYMMETRIC", "WAITER"]
@dataclass
class Table:
    """Workload: one think time and one eat time (in ticks) per philosopher."""
    think: list
    eat: list
    def __post_init__(self):
        if len(self.think) != len(self.eat) or len(self.think) < 2:
            raise ValueError("need at least 2 philosophers with matching think/eat lists")
        if any(not isinstance(x, int) or x < 1 for x in self.think + self.eat):
            raise ValueError("think and eat times must be integers of at least 1")
    @property
    def n(self):
        return len(self.think)
@dataclass
class Result:
    strategy: str
    ticks: int
    meals: list
    waits: list = field(default_factory=list)
    timeline: list = field(default_factory=list)
    deadlock_tick: int = -1
    deadlock_info: list = field(default_factory=list)
    @property
    def total_meals(self):
        return sum(self.meals)
    @property
    def max_wait(self):
        return max(self.waits) if self.waits else 0
    @property
    def avg_wait(self):
        return sum(self.waits) / len(self.waits) if self.waits else 0.0
def acquire_order(strategy, i, n):
    """Resources philosopher i collects, in order. Fork i is left, fork (i+1)%n is right."""
    left, right = i, (i + 1) % n
    if strategy == "NAIVE":
        return [("fork", left), ("fork", right)]
    if strategy == "ORDERED":                       # lower-numbered fork first, always
        return [("fork", min(left, right)), ("fork", max(left, right))]
    if strategy == "ASYMMETRIC":                    # odd philosophers reach right first
        pair = [("fork", left), ("fork", right)]
        return pair if i % 2 == 0 else pair[::-1]
    if strategy == "WAITER":                        # at most n-1 philosophers may compete
        return [("seat", 0), ("fork", left), ("fork", right)]
    raise ValueError("unknown strategy " + strategy)
def simulate(strategy, table, max_ticks=60):
    """Tick simulation. Each tick a hungry philosopher takes at most one resource."""
    n = table.n
    owner, seats = [None] * n, n - 1
    phase, timer = ["think"] * n, list(table.think)
    plan = [acquire_order(strategy, i, n) for i in range(n)]
    step, hungry_since = [0] * n, [0] * n
    res = Result(strategy, 0, [0] * n, timeline=[""] * n)
    for t in range(1, max_ticks + 1):
        progress = False
        for i in range(n):                          # philosophers act in index order
            if phase[i] == "think":
                timer[i] -= 1
                progress = True
                if timer[i] == 0:
                    phase[i], hungry_since[i] = "hungry", t
            elif phase[i] == "hungry":
                kind, idx = plan[i][step[i]]
                if kind == "seat" and seats > 0:
                    seats -= 1
                elif kind == "fork" and owner[idx] is None:
                    owner[idx] = i
                else:
                    continue                        # blocked: wait for the resource
                step[i] += 1
                progress = True
                if step[i] == len(plan[i]):
                    phase[i], timer[i] = "eat", table.eat[i]
                    res.waits.append(t - hungry_since[i])
            else:                                   # eating
                timer[i] -= 1
                progress = True
                if timer[i] == 0:
                    for kind, idx in plan[i]:
                        if kind == "fork":
                            owner[idx] = None
                        else:
                            seats += 1
                    res.meals[i] += 1
                    phase[i], timer[i], step[i] = "think", table.think[i], 0
        for i in range(n):
            assert not (phase[i] == "eat" and phase[(i + 1) % n] == "eat"), "fork shared!"
            res.timeline[i] += {"think": "T", "hungry": "h", "eat": "E"}[phase[i]]
        res.ticks = t
        if not progress:                            # nothing moved: deadlock
            res.deadlock_tick = t
            for i in range(n):
                held = [idx for kind, idx in plan[i][:step[i]] if kind == "fork"]
                kind, idx = plan[i][step[i]]
                what = "a seat" if kind == "seat" else "fork %d (held by P%d)" % (idx, owner[idx])
                res.deadlock_info.append("P%d holds %s, waits for %s"
                                         % (i, held or "nothing", what))
            break
    return res
def read_table():
    n = int(input("Number of philosophers: "))
    think = [int(x) for x in input("Think times (%d values): " % n).split()]
    eat = [int(x) for x in input("Eat times (%d values): " % n).split()]
    if len(think) != n or len(eat) != n:
        raise ValueError("give exactly %d values for each list" % n)
    return Table(think, eat)
def report(table, title, ticks=60):
    print("\n== %s ==" % title)
    print("Philosophers: %d | simulated ticks: %d" % (table.n, ticks))
    print("\n%-11s %5s %6s %8s %8s  %s"
          % ("Strategy", "Meals", "Fewest", "AvgWait", "MaxWait", "Outcome"))
    results = [simulate(s, table, ticks) for s in STRATEGIES]
    for r in results:
        outcome = "DEADLOCK at tick %d" % r.deadlock_tick if r.deadlock_tick > 0 else "ok"
        print("%-11s %5d %6d %8.1f %8d  %s"
              % (r.strategy, r.total_meals, min(r.meals), r.avg_wait, r.max_wait, outcome))
    for r in results:
        if r.deadlock_info:
            print("\nState when %s froze:" % r.strategy)
            for line in r.deadlock_info:
                print("  " + line)
    return results
def timeline(res, width=30):
    print("\nTimeline of %s (T think, h hungry, E eating):" % res.strategy)
    for i, line in enumerate(res.timeline):
        print("  P%d %s" % (i, line[:width]))
if __name__ == "__main__":
    if "--input" in sys.argv:
        report(read_table(), "Your table")
    else:
        report(Table([2] * 5, [3] * 5), "Run 1 - five philosophers, identical habits")
        timeline(simulate("ASYMMETRIC", Table([2] * 5, [3] * 5)))
        report(Table([1] * 3, [3] * 3), "Run 2 - three philosophers, heavy hunger")
