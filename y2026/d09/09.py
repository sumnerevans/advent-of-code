#! /usr/bin/env python3

import functools as ft
import heapq
import itertools as it
import math
import operator
import re
import sys
import time
from collections.abc import Callable, Generator, Iterable, Iterator
from enum import Enum
from fractions import Fraction
from typing import Any, TypeVar

TEST = True
DEBUG = False
STDIN = False
INFILENAME = "09.txt"
TEST1FILENAME = "09.test.01.txt"
TEST2FILENAME = "09.test.02.txt"
for arg in sys.argv:
    if arg == "--notest":
        TEST = False
    if arg == "--debug":
        DEBUG = True
    if arg == "--stdin":
        STDIN = True


class bcolors:
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKCYAN = "\033[96m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"


# Type variables
K = TypeVar("K")
V = TypeVar("V")


# Enums
class BoundsType(Enum):
    """
    Different types of bounds to use while computing adjacencies.

    RANGE:      [low, high)
    INCLUSIVE:  [low, high]
    EXCLUSIVE:  (low, high)
    """

    RANGE = "range"
    INCLUSIVE = "inclusive"
    EXCLUSIVE = "exclusive"


class AdjacenciesType(Enum):
    """
    Different types of bounds to use while computing adjacencies.

    COMPASS: only directions where a single dimension changes (without diagonals)
    ALL:     all adjacencies including diagonals
    """

    COMPASS = "compass"
    ALL = "all"


# Modified range functions
def irange(start, end=None, step=1) -> Generator[int, None, None]:
    """Inclusive range function."""
    if end is None:
        start, end = 0, start
    yield from range(start, end + 1, step)


def dirange(start, end=None, step=1) -> Generator[int, None, None]:
    """
    Directional, inclusive range. This range function is an inclusive version of
    :class:`range` that figures out the correct step direction to make sure that it goes
    from `start` to `end`, even if `end` is before `start`.

    >>> dirange(2, -2)
    [2, 1, 0, -1, -2]
    >>> dirange(-2)
    [0, -1, -2]
    >>> dirange(2)
    [0, 1, 2]
    """
    assert step > 0
    if end is None:
        start, end = 0, start

    if end >= start:
        yield from irange(start, end, step)
    else:
        yield from range(start, end - 1, -step)


# Utilities
def allints(s: str) -> Iterator[int]:
    """
    Returns a list of all of the integers in the string.
    """
    return (int(m.group(0)) for m in re.finditer(r"-?\d+", s))


def bitstrtoint(s: str | list[int | str | bool]) -> int:
    if isinstance(s, list):
        if isinstance(s[0], bool):
            s = list(map(int, s))

        s = "".join(map(str, s))
    return int(s, 2)


def chunks(iterable, n):
    if n < 1:
        raise Exception("not allowed")
    itertype = type(iterable) if type(iterable) in (list, set, tuple) else list

    container = []
    for x in iterable:
        container.append(x)
        if len(container) == n:
            yield itertype(container)
            container = []

    if len(container) > 0:
        yield itertype(container)


def dijkstra(
    next_states: Callable[[K], Iterable[tuple[int, K]]],
    start: K,
    end_state: Callable[[K], bool],
) -> int:
    """
    A simple implementation of Dijkstra's shortest path algorithm for finding the
    shortest path from ``start`` to any element where ``end_state(el) == True``.

    Arguments:
    :param next_states: a function which gives the next possible states of the graph from a given
        node.
    :param start: the start location of the search
    :param end_state: a function which determines if a given element is an end state or not.
    """
    Q = []
    D = {}
    heapq.heappush(Q, (0, start))
    seen = set()

    while Q:
        cost, el = heapq.heappop(Q)
        if el in seen:
            continue
        if end_state(el):
            return D[el]
        seen.add(el)
        for c, x in next_states(el):
            if cost + c < D.get(x, math.inf):
                D[x] = cost + c
                heapq.heappush(Q, (cost + c, x))

    assert False, "No path found to any end state"


def dijkstra_g(G: dict[K, Iterable[tuple[int, K]]], start: K, end: K) -> int:
    return dijkstra(lambda x: G[x], start, lambda x: x == end)


def grid_adjs(
    coord: tuple[int, ...],
    bounds: tuple[tuple[int, int], ...] | None = None,
    adjs_type: AdjacenciesType = AdjacenciesType.COMPASS,
    bounds_type: BoundsType = BoundsType.RANGE,
) -> Iterable[tuple[int, ...]]:
    """
    Compute the compass adjacencies for a given :math:`n`-dimensional point. Bounds can
    be specified, and only adjacent coordinates within those bounds will be returned.
    Bounds can be specified as any one of the :class:`BoundsType`s.

    :param coord: coordinate to calculate the adjacencies of
    :param bounds: ``(high, low)`` tuples for each of the dimensions
    :param adjs_type: the :class:`AdjacenciesType` to use
    :param bounds_type: the :class:`BoundsType` to use
    """
    # Iterate through all of the deltas for the N dimensions of the coord. A delta is
    # -1, 0, or 1 indicating that the adjacent cell is one lower, same level, or higher
    # than the given coordinate.
    for delta in it.product((-1, 0, 1), repeat=len(coord)):
        if all(d == 0 for d in delta):
            # This is the coord itself, skip.
            continue

        if adjs_type == AdjacenciesType.COMPASS and sum(map(abs, delta)) > 1:
            # For compass adjacencies, we only care when there's only one dimension
            # different than the coordinate.
            continue

        if bounds is not None:
            in_bounds = True
            for i, (d, (low, high)) in enumerate(zip(delta, bounds)):
                if bounds_type == BoundsType.RANGE:
                    in_bounds &= low <= coord[i] + d < high
                elif bounds_type == BoundsType.INCLUSIVE:
                    in_bounds &= low <= coord[i] + d <= high
                elif bounds_type == BoundsType.EXCLUSIVE:
                    in_bounds &= low < coord[i] + d < high
                if not in_bounds:
                    continue

            if not in_bounds:
                continue
        yield tuple(c + d for c, d in zip(coord, delta))


def infer_one_to_one_from_possibles(possibles: dict[K, set[V]]) -> dict[K, V]:
    """
    This goes through a dictionary of key to potential values and computes the true
    value using simple inference where if a key can only be a single value, then it must
    be that value. For example::

        A -> {X, Y}
        B -> {Y}
        C -> {X, Z}

    then ``B`` must be ``Y``, which means that ``A`` cannot be ``Y``, thus ``A`` must be
    ``X``, and by the same logic ``C`` must be ``Z``.
    """
    inferred = {}
    while len(possibles):
        # Find the item that only has one possibility associated with it and pull it out
        # of the possibles dictionary, and remove the ingredient from all of the other
        # sets.
        for key, possible_fields in possibles.items():
            if len(possible_fields) == 1:
                inferred[key] = possible_fields.pop()
                remove_item = inferred[key]
                del possibles[key]
                break
        else:  # nobreak
            assert False, "No keys have a single possible value"

        for x in possibles:
            if remove_item in possibles[x]:
                possibles[x].remove(remove_item)

    return inferred


def int_points_between(
    start: tuple[int, int], end: tuple[int, int]
) -> Generator[tuple[int, int], None, None]:
    """
    Return a generator of all of the integer points between two given points. Note that
    you are *not* guaranteed that the points will be given from `start` to `end`, but
    all points will be included.
    """
    x1, y1 = start
    x2, y2 = end
    if x1 == x2:
        yield from ((x1, y) for y in dirange(y1, y2))
    elif y1 == y2:
        yield from ((x, y1) for x in dirange(x1, x2))
    else:
        # If `x1 > x2`, that means that `start` is to the right of `end`, so we need to
        # switch the points around so iteration always goes in the positive `x`
        # direction.
        if x1 > x2:
            x1, x2, y1, y2 = x2, x1, y2, y1
        dy = y2 - y1
        dx = x2 - x1
        slope = Fraction(dy, dx)
        for i in irange(dy // slope.numerator):
            yield (x1 + (i * slope.denominator), y1 + (i * slope.numerator))


def invert_dict(d: dict[K, V]) -> dict[V, K]:
    return {v: k for k, v in d.items()}


def invert_graph(graph: dict[K, Iterable[V]]) -> dict[V, set[K]]:
    new_graph = {}
    for k, vals in graph.items():
        for v in vals:
            if v not in new_graph:
                new_graph[v] = set()
            new_graph[v].add(k)
    return new_graph


def irot(x: int, y: int, deg: int, origin: tuple[int, int] = (0, 0)) -> tuple[int, int]:
    """
    Rotate an integer point ``(x, y)`` by ``deg`` around the ``origin``. Only works when
    ``deg % 90 == 0``.
    """
    transformed_x = x - origin[0]
    transformed_y = y - origin[1]
    assert deg % 90 == 0
    for _ in range((deg // 90) % 4):
        transformed_x, transformed_y = -transformed_y, transformed_x
    return (transformed_x + origin[0], transformed_y + origin[1])


def manhattan(x1: int, y1: int, x2: int = 0, y2: int = 0) -> int:
    return abs(x2 - x1) + abs(y2 - y1)


def maplist(fn: Callable[[K], V], l: Iterable[K]) -> list[V]:
    return list(map(fn, l))


def pbits(num: int, pad: int = 32) -> str:
    """Return the bits of `num` in binary with the given padding."""
    return bin(num)[2:].zfill(pad)


def prod(it: Iterable):
    return ft.reduce(operator.mul, it, 1)


def rematch(pattern: str, s: str) -> re.Match:
    match = re.fullmatch(pattern, s)
    assert match is not None
    return match


def car(tup: tuple[Any, Any]):
    return tup[0]


def cdr(tup: tuple[Any, Any]):
    return tup[1]


def rot(
    x: float, y: float, deg: float, origin: tuple[float, float] = (0, 0)
) -> tuple[float, float]:
    """
    Rotate a point by `deg` around the `origin`. This does floating-point math, so
    you may encounter precision errors.
    """
    theta = deg * math.pi / 180
    x2 = (x - origin[0]) * math.cos(theta) - (y - origin[1]) * math.sin(theta)
    y2 = (x - origin[0]) * math.sin(theta) + (y - origin[1]) * math.cos(theta)
    return (x2 + origin[0], y2 + origin[1])


def seqminmax(sequence: Iterable[int]) -> tuple[int, int]:
    """
    Returns a tuple containing the minimum and maximum element of the ``sequence``.
    """
    min_, max_ = math.inf, -math.inf
    for x in sequence:
        min_ = min(min_, x)
        max_ = max(max_, x)
    return int(min_), int(max_)


def sizezip(*iterables: list | set) -> Iterable[tuple]:
    """
    Same as the :class:`zip` function, but verifies that the lengths of the
    :class:`list`s or :class:`set`s are the same.
    """
    assert len({len(x) for x in iterables}) == 1
    yield from zip(*iterables)


def window(
    iterable: list[K] | str,
    n: int,
) -> Iterable[tuple[K | str, ...]]:
    """
    Return a sliding window of size ``n`` of the given iterable.
    """
    for start_idx in range(len(iterable) - n + 1):
        yield tuple(iterable[start_idx + idx] for idx in range(n))


print(f"\n{'=' * 30}\n")

# Read the input
if STDIN:
    input_lines: list[str] = [l.strip() for l in sys.stdin.readlines()]
else:
    with open(INFILENAME) as f:
        input_lines: list[str] = [l.strip() for l in f]

# Try and read in the test files.
try:
    with open(TEST1FILENAME) as f:
        test1_lines: list[str] = [l.strip() for l in f]
except Exception:
    test1_lines = []

try:
    with open(TEST2FILENAME) as f:
        test2_lines: list[str] = [l.strip() for l in f]
except Exception:
    test2_lines = []


# Shared
########################################################################################


# Part 1
########################################################################################
print("Part 1:")


def part1(lines: list[str], test: bool = False) -> int:
    R = len(lines)
    C = len(lines[0])

    board = [[c for c in l] for l in lines]

    while True:
        new_board = [[c for c in l] for l in board]
        deduction = False

        for r, l in enumerate(board):
            for c, cell in enumerate(l):
                if cell != ".":
                    new_board[r][c] = cell
                    continue
                options = {"|", "-", "F", "7", "L", "J"}
                if c == 0:
                    options.discard("-")
                    options.discard("7")
                    options.discard("J")
                if c > 0:
                    if board[r][c - 1] in ("|", "J", "7", "#"):
                        options.discard("-")
                        options.discard("7")
                        options.discard("J")
                    if board[r][c - 1] in ("-", "F", "L"):
                        options.discard("|")
                        options.discard("F")
                        options.discard("L")
                if c < C - 1:
                    if board[r][c + 1] in ("-", "J", "7"):
                        options.discard("|")
                        options.discard("7")
                        options.discard("J")
                    if board[r][c + 1] in ("|", "F", "L", "#"):
                        options.discard("-")
                        options.discard("F")
                        options.discard("L")
                if c == C - 1:
                    options.discard("-")
                    options.discard("F")
                    options.discard("L")

                if r == 0:
                    options.discard("|")
                    options.discard("L")
                    options.discard("J")
                if r > 0:
                    if board[r - 1][c] in ("F", "7", "|"):
                        options.discard("F")
                        options.discard("7")
                        options.discard("-")
                    if board[r - 1][c] in ("L", "J", "-", "#"):
                        options.discard("L")
                        options.discard("J")
                        options.discard("|")
                if r < R - 1:
                    if board[r + 1][c] in ("F", "7", "-", "#"):
                        options.discard("F")
                        options.discard("7")
                        options.discard("|")
                    if board[r + 1][c] in ("L", "J", "|"):
                        options.discard("L")
                        options.discard("J")
                        options.discard("-")
                if r == R - 1:
                    options.discard("|")
                    options.discard("F")
                    options.discard("7")

                if len(options) == 1:
                    new_board[r][c] = next(iter(options))
                    deduction = True

        if not deduction:
            break
        board = new_board

    ans = 0

    for r, row in enumerate(board):
        for c, cell in enumerate(row):
            match cell:
                case "|":
                    v = 2
                case "-":
                    v = 3
                case "F":
                    v = 5
                case "7":
                    v = 7
                case "L":
                    v = 11
                case "J":
                    v = 13
                case _:
                    continue

            pos_factor = r + 1 + c * 1000
            ans += pos_factor * v

    return ans


# Run test on part 1
if TEST:
    print("Running test... ", end="")
    if not test1_lines:
        print(f"{bcolors.FAIL}No test configured!{bcolors.ENDC}")
    else:
        test_ans_part1 = part1(test1_lines, test=True)
        expected = 1853455
        if expected is None:
            print(f"{bcolors.FAIL}No test configured!{bcolors.ENDC}")
        elif test_ans_part1 == expected:
            print(f"{bcolors.OKGREEN}PASS{bcolors.ENDC}")
        else:
            print(f"{bcolors.FAIL}FAIL{bcolors.ENDC}")
            print(f"{bcolors.FAIL}Result: {test_ans_part1} != {expected}{bcolors.ENDC}")
            assert False

        print("Result:", test_ans_part1)
        print()

part1_start = time.time()
print("Running input...")
ans_part1 = part1(input_lines)
part1_end = time.time()
print("Result:", ans_part1)

tries = [
    7748075918,
    # Store the attempts that failed here.
]
if tries:
    print("Tries Part 1:", tries)
    assert ans_part1 not in tries, "Same as an incorrect answer!"


# Regression Test
expected = 7900614718
if expected is not None:
    assert ans_part1 == expected

# Part 2
########################################################################################
print("\nPart 2:")

sys.setrecursionlimit(10000000)


def detect_loop(board: tuple[tuple[str, ...], ...]) -> bool:
    # for r in board:
    #     print(r)
    covered = set()
    for r, l in enumerate(board):
        for c, cell in enumerate(l):
            if cell == "#":
                covered.add((r, c))

    def dfs(cur_r, cur_c, d) -> list[tuple[int, int]] | None:
        # print('dfs', cur_r, cur_c, d)
        if cur_r == 0 and cur_c == 0 and d == 'l':
            return [(0,0)]

        dfs_res = None
        match board[cur_r][cur_c]:
            case "|":
                if d == 'd':
                    dfs_res =  dfs(cur_r + 1, cur_c, 'd')
                elif d == 'u':
                    dfs_res =  dfs(cur_r - 1, cur_c, 'u')
                else:
                    assert False
            case "-":
                if d == 'l':
                    dfs_res =  dfs(cur_r, cur_c - 1, 'l')
                elif d == 'r':
                    dfs_res =  dfs(cur_r, cur_c + 1 ,'r')
                else:
                    assert False
            case "F":
                if d == 'u':
                    dfs_res =  dfs(cur_r, cur_c + 1, 'r')
                elif d == 'l':
                    dfs_res =  dfs(cur_r + 1, cur_c, 'd')
                else:
                    assert False, d
            case "7":
                if d == 'u':
                    dfs_res =  dfs(cur_r, cur_c - 1, 'l')
                elif d == 'r':
                    dfs_res =  dfs(cur_r + 1, cur_c, 'd')
                else:
                    assert False
            case "L":
                if d == 'd':
                    dfs_res =  dfs(cur_r, cur_c + 1, 'r')
                elif d == 'l':
                    dfs_res =  dfs(cur_r - 1, cur_c, 'u')
                else:
                    assert False
            case "J":
                if d == 'd':
                    dfs_res =  dfs(cur_r, cur_c - 1, 'l')
                elif d == 'r':
                    dfs_res =  dfs(cur_r - 1, cur_c, 'u')
                else:
                    assert False
            case _:
                return None

        # print('ohea', dfs_res)
        if dfs_res:
            return [(cur_r, cur_c)] + dfs_res

    res = dfs(1,0, 'd')
    if res:
        covered = covered.union( res)
        return len(covered)!=len(board)*len(board[0])
    else:
        return False



def part2(lines: list[str], test: bool = False) -> int:
    R = len(lines)
    C = len(lines[0])

    board = tuple(tuple(c for c in l) for l in lines)

    frontier = {board}
    seen = set()

    while len(frontier):
        cur = frontier.pop()
        if detect_loop(cur):
            print(cur)
            continue

        empty_r = 0
        empty_c = 0
        found_empty = False
        for r, l in enumerate(cur):
            for c, cell in enumerate(l):
                if cell == ".":
                    empty_r = r
                    empty_c = c
                    found_empty = True
                    break
            if found_empty:
                break

        print("CONSIDER", empty_r, empty_c)
        # for r in cur:
        #     print(r)
        print(f"|frontier| = {len(frontier)}")
        # for f in frontier:
        #     for r in f:
        #         print(r)

        if not found_empty:
            print("FOUND")
            if not detect_loop(cur):
                print("NO LOOP")
                valid = cur
                break
            continue

        options = {"|", "-", "F", "7", "L", "J"}
        if empty_c == 0:
            options.discard("-")
            options.discard("7")
            options.discard("J")
        if empty_c > 0:
            if cur[empty_r][empty_c - 1] in ("|", "J", "7", "#"):
                options.discard("-")
                options.discard("7")
                options.discard("J")
            if cur[empty_r][empty_c - 1] in ("-", "F", "L"):
                options.discard("|")
                options.discard("F")
                options.discard("L")
        if empty_c < C - 1:
            if cur[empty_r][empty_c + 1] in ("-", "J", "7"):
                options.discard("|")
                options.discard("7")
                options.discard("J")
            if cur[empty_r][empty_c + 1] in ("|", "F", "L", "#"):
                options.discard("-")
                options.discard("F")
                options.discard("L")
        if empty_c == C - 1:
            options.discard("-")
            options.discard("F")
            options.discard("L")

        if empty_r == 0:
            options.discard("|")
            options.discard("L")
            options.discard("J")
        if empty_r > 0:
            if cur[empty_r - 1][empty_c] in ("F", "7", "|"):
                options.discard("F")
                options.discard("7")
                options.discard("-")
            if cur[empty_r - 1][empty_c] in ("L", "J", "-", "#"):
                options.discard("L")
                options.discard("J")
                options.discard("|")
        if empty_r < R - 1:
            if cur[empty_r + 1][empty_c] in ("F", "7", "-", "#"):
                options.discard("F")
                options.discard("7")
                options.discard("|")
            if cur[empty_r + 1][empty_c] in ("L", "J", "|"):
                options.discard("L")
                options.discard("J")
                options.discard("-")
        if empty_r == R - 1:
            options.discard("|")
            options.discard("F")
            options.discard("7")

        # print(options)
        for o in options:
            new_board = tuple(
                tuple(
                    o if r == empty_r and c == empty_c else cell
                    for c, cell in enumerate(row)
                )
                for r, row in enumerate(cur)
            )
            if new_board not in seen:
                frontier.add(new_board)
                seen.add(new_board)

    for r in valid:
        print(r)

    ans = 0

    for r, row in enumerate(valid):
        for c, cell in enumerate(row):
            match cell:
                case "|":
                    v = 2
                case "-":
                    v = 3
                case "F":
                    v = 5
                case "7":
                    v = 7
                case "L":
                    v = 11
                case "J":
                    v = 13
                case _:
                    continue

            pos_factor = r + 1 + c * 1000
            # print(r, c, pos_factor, v, pos_factor * v)
            ans += pos_factor * v

    return ans


# Run test on part 2
if TEST:
    print("Running test... ", end="")
    if not test2_lines:
        print(f"{bcolors.FAIL}No test configured!{bcolors.ENDC}")
    else:
        test_ans_part2 = part2(test2_lines, test=True)
        expected = 662985
        if expected is None:
            print(f"{bcolors.FAIL}No test configured!{bcolors.ENDC}")
        elif test_ans_part2 == expected:
            print(f"{bcolors.OKGREEN}PASS{bcolors.ENDC}")
        else:
            print(f"{bcolors.FAIL}FAIL{bcolors.ENDC}")
            print(f"{bcolors.FAIL}Result: {test_ans_part2} != {expected}{bcolors.ENDC}")
            assert False

        print("Result:", test_ans_part2)
        print()

part2_start = time.time()
print("Running input...")
ans_part2 = part2(input_lines)
part2_end = time.time()
print("Result:", ans_part2)

tries2 = [
    # Store the attempts that failed here.
]
if tries2:
    print("Tries Part 2:", tries2)
    assert ans_part2 not in tries2, "Same as an incorrect answer!"

# Regression Test
expected = None  # (<>)
if expected is not None:
    assert ans_part2 == expected

if DEBUG:
    part1_time = part1_end - part1_start
    part2_time = part2_end - part2_start
    print()
    print("DEBUG:")
    print(f"Part 1: {part1_time * 1000}ms")
    print(f"Part 2: {part2_time * 1000}ms")
    print(f"TOTAL: {(part1_time + part2_time) * 1000}ms")
