#! /usr/bin/env python3

import sys
import time

TEST = True
DEBUG = False
STDIN = False
INFILENAME = "04.txt"
TEST1FILENAME = "04.test.01.txt"
TEST2FILENAME = "04.test.02.txt"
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


def works(barcode: str, sequence: str) -> str | None:
    seq = [x for x in sequence]
    idx = 0
    for b in barcode:
        s = seq[idx]

        if b == "?":
            pass
        elif s == "?":
            seq[idx] = b
        elif s == b:
            pass
        else:
            return None
        idx = (idx + 1) % len(seq)
    return "".join(seq)


def part1(lines: list[str], test: bool = False) -> int:
    ans = 0

    for barcode in lines:
        found = False
        for i in range(1, len(barcode) + 1):
            if s := works(barcode, barcode[:i]):
                ans += len(s)
                found = True
                break
        if not found:
            print(barcode)
            assert False

    return ans


# Run test on part 1
if TEST:
    print("Running test... ", end="")
    if not test1_lines:
        print(f"{bcolors.FAIL}No test configured!{bcolors.ENDC}")
    else:
        test_ans_part1 = part1(test1_lines, test=True)
        expected = 16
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
    7060,
]
if tries:
    print("Tries Part 1:", tries)
    assert ans_part1 not in tries, "Same as an incorrect answer!"


# Regression Test
expected = None  # (<>)
if expected is not None:
    assert ans_part1 == expected

# Part 2
########################################################################################
print("\nPart 2:")


def part2(lines: list[str], test: bool = False) -> int:
    ans = 0

    barcode = "".join(lines)

    for i in range(1, len(barcode) + 1):
        if s := works(barcode, barcode[:i]):
            return len(s)

    return ans


# Run test on part 2
if TEST:
    print("Running test... ", end="")
    if not test2_lines:
        print(f"{bcolors.FAIL}No test configured!{bcolors.ENDC}")
    else:
        test_ans_part2 = part2(test2_lines, test=True)
        expected = 16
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
expected = 1581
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
