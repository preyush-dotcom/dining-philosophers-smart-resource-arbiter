"""Smart Resource Arbiter: picks a deadlock-free fork strategy from the table's features."""
import sys
import threading
import time
from dining_sim import Table, STRATEGIES, simulate, read_table
class Features:
    """Workload features used by the selector."""
    def __init__(self, table):
        self.n = table.n
        self.mean_think = sum(table.think) / table.n
        self.mean_eat = sum(table.eat) / table.n
    @property
    def pressure(self):
        """Share of a philosopher's cycle spent eating (high = forks in heavy demand)."""
        return self.mean_eat / (self.mean_eat + self.mean_think)
def choose_strategy(f):
    """Rule-based selector. NAIVE is never chosen because it can deadlock."""
    if f.n == 2:
        return "ORDERED", "two philosophers, two forks - one global fork order is enough"
    if f.n <= 4 and f.pressure >= 0.40:
        return "WAITER", ("small, busy table (pressure %.0f%%) - n-1 seats keep the longest wait low"
                          % (f.pressure * 100))
    if f.n >= 5:
        return "ASYMMETRIC", "large table - alternating pick-up order lets non-neighbours eat together"
    return "ORDERED", ("small, light-load table (pressure %.0f%%) - a fork order is simplest"
                       % (f.pressure * 100))
def thread_demo(strategy, n=5, meals=30):
    """Run real threads and check mutual exclusion, completion and absence of deadlock."""
    if strategy not in ("ORDERED", "ASYMMETRIC", "WAITER"):
        raise ValueError("only deadlock-free strategies are run with real threads")
    forks = [threading.Lock() for _ in range(n)]
    seats = threading.Semaphore(n - 1)
    state, eating, eaten, conflicts = threading.Lock(), [False] * n, [0] * n, []
    def philosopher(i):
        left, right = i, (i + 1) % n
        if strategy == "ORDERED":
            first, second = min(left, right), max(left, right)
        elif strategy == "ASYMMETRIC":
            first, second = (left, right) if i % 2 == 0 else (right, left)
        else:
            first, second = left, right
        for _ in range(meals):
            time.sleep(0.0005)                         # think
            if strategy == "WAITER":
                seats.acquire()
            with forks[first]:
                with forks[second]:
                    with state:
                        eating[i] = True
                        if eating[(i - 1) % n] or eating[(i + 1) % n]:
                            conflicts.append(i)
                    time.sleep(0.0005)                 # eat
                    with state:
                        eating[i] = False
                    eaten[i] += 1
            if strategy == "WAITER":
                seats.release()
    threads = [threading.Thread(target=philosopher, args=(i,), daemon=True) for i in range(n)]
    for th in threads:
        th.start()
    for th in threads:
        th.join(timeout=20)
    return sum(eaten), n * meals, len(conflicts), not any(th.is_alive() for th in threads)
def report(table, title, ticks=60):
    f = Features(table)
    name, reason = choose_strategy(f)
    print("\n== %s ==" % title)
    print("Philosophers: %d | mean think %.1f | mean eat %.1f | pressure %.0f%%"
          % (f.n, f.mean_think, f.mean_eat, f.pressure * 100))
    print("Selected :", name, "->", reason)
    print("\n%-11s %5s %6s %8s  %s" % ("Strategy", "Meals", "Fewest", "MaxWait", "Outcome"))
    for s in STRATEGIES:
        r = simulate(s, table, ticks)
        outcome = "DEADLOCK at tick %d" % r.deadlock_tick if r.deadlock_tick > 0 else "ok"
        mark = "  <-- selected" if s == name else ""
        print("%-11s %5d %6d %8d  %s%s" % (s, r.total_meals, min(r.meals), r.max_wait, outcome, mark))
    done, wanted, conflicts, finished = thread_demo(name)
    print("Thread check (%s, 5 real threads): %d/%d meals, conflicts: %d, finished: %s"
          % (name, done, wanted, conflicts, finished))
def demo_tables():
    return [("Run 1 - five busy philosophers", Table([4] * 5, [3] * 5)),
            ("Run 2 - three very hungry philosophers", Table([2] * 3, [6] * 3)),
            ("Run 3 - four relaxed philosophers", Table([8] * 4, [2] * 4)),
            ("Run 4 - six philosophers with mixed habits",
             Table([3, 5, 2, 6, 4, 3], [2, 4, 3, 2, 5, 3]))]
if __name__ == "__main__":
    if "--input" in sys.argv:
        report(read_table(), "Your table")
    else:
        for title, table in demo_tables():
            report(table, title)
