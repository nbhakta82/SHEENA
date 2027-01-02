#!/usr/bin/env python3
"""Each simulated patient has an own stream of random numbers, and uses each number once.

Copy this file to checks/full/N_own_stream.py and fill in the function marked TODO. See playbooks/4-build.md. An
engine started from templates/engine-patient.py reports its numbers already: the head of that file gives the two lines
that go here.

Why this check exists. A replay of a legacy run feeds the engine the legacy model's random numbers, so it cannot see a
fault in the engine's own stream. In one project a compiler removed draws whose values were not used (numbers that were
meant to be skipped), so each patient's weekly numbers repeated the numbers drawn at the start of life. Every replay
passed; only a comparison of averages showed it.

The engine needs a way to report the random numbers it actually used for a few patients, in the order it used them
(an option such as return_streams=True), split into the numbers drawn once per patient and the first numbers drawn in
the cycles. Report what was asked for and nothing else. Where a patient stopped drawing (died, left the model) before
the last position reported, leave the rest of that patient's row as "not a number" (numpy.nan): never fill it from the
stream the engine was given, or the check compares the stream with itself and an engine that draws nothing in its
cycles passes. The check then tests:

  1. within a patient no number is used twice;
  2. no two patients share a stream, and another seed gives other numbers;
  3. a patient's numbers do not depend on how many patients are run;
  4. if REFERENCE is filled in: the numbers are the positions of an independent stream made with the same seeding, in
     order, so a number that is drawn and not used still moves the stream on;
  5. numbers were drawn in the cycles at all, by at least MIN_FULL patients to the last position reported, and no
     patient's row has a number after a gap. The output says how many patients drew every number.

    python checks/full/N_own_stream.py              run the check on the project's engine
    python checks/full/N_own_stream.py --self-test  show that the check can fail (toy generators, no project code)

Also compare the engine's own-stream results with the replay on a quantity that depends on the order of the draws, by
tools/mc_compare.py (playbooks/5-verify.md). Uses only numpy.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

N, SEED = 2000, 7
MIN_FULL = 30            # the least number of patients who must have drawn every number reported, so the later positions are tested


def used(n, seed):
    """TODO: the random numbers the engine used for the first n patients with this seed, in order of use:
    {"once": array (n, a) of the numbers drawn once per patient, "cycles": array (n, b) of the first b numbers drawn in the cycles}."""
    raise NotImplementedError("fill in used() in checks/full/N_own_stream.py")


REFERENCE = None      # TODO, optional: a function (n, seed, length) -> array (n, length), the same stream made independently


def check(used_fn, reference_fn=None, n=N, seed=SEED):
    problems = []
    u = used_fn(n, seed)
    once, cycles = np.asarray(u["once"], dtype=float), np.asarray(u["cycles"], dtype=float)
    both = np.concatenate([once, cycles], axis=1)
    drawn = ~np.isnan(both)                                         # not a number: the patient had stopped drawing
    repeats = int(sum(int(d.sum()) - len(np.unique(row[d])) for row, d in zip(both, drawn)))
    full = int(drawn.all(axis=1).sum())
    print(f"{n} patients, {once.shape[1]} numbers once per patient and the first {cycles.shape[1]} of the cycles: {repeats} numbers used twice within a patient")
    print(f"{full} of the {n} patients drew every one of these numbers; the others stopped drawing earlier")
    if repeats:
        problems.append(f"{repeats} random numbers are used more than once within a patient (a draw that was meant to be skipped may have been removed)")
    if int((drawn[:, 1:] & ~drawn[:, :-1]).sum()):
        problems.append("a patient's row has a number after a gap: report the numbers in the order they were asked for, and nothing after the last")
    if cycles.shape[1] and not drawn[:, once.shape[1]].any():
        problems.append("no patient drew a number in the cycles: the engine reports none, or uses in its cycles the numbers drawn at the start")
    elif full < min(MIN_FULL, n):
        problems.append(f"only {full} patients drew every number reported ({min(MIN_FULL, n)} are needed): the later positions are not tested. "
                        "Report fewer cycles or run more patients, or the engine stops drawing where it should not")
    first = both[drawn[:, 0], 0] if both.shape[1] else np.empty(0)
    if len(np.unique(first)) < len(first):
        problems.append("two patients start with the same random number: they share a stream")
    other = used_fn(n, seed + 1)
    # all the numbers, not only those drawn once: a model that draws nothing before its first cycle has none of those
    if drawn.any() and np.array_equal(np.concatenate([np.asarray(other["once"], dtype=float), np.asarray(other["cycles"], dtype=float)], axis=1), both, equal_nan=True):
        problems.append("another seed gives the same numbers")
    few = used_fn(max(2, n // 10), seed)
    m = len(np.asarray(few["once"]))
    if not (np.array_equal(np.asarray(few["once"], dtype=float), once[:m], equal_nan=True)
            and np.array_equal(np.asarray(few["cycles"], dtype=float), cycles[:m], equal_nan=True)):
        problems.append("a patient's random numbers change with the number of patients run")
    if reference_fn is not None:
        ref = np.asarray(reference_fn(n, seed, both.shape[1]), dtype=float)
        same = ref.shape == both.shape and np.array_equal(ref[drawn], both[drawn])
        print(f"the numbers used are the positions 0 to {both.shape[1] - 1} of the reference stream, in order: {same}")
        if not same:
            problems.append("the numbers used are not the reference stream in order")
    else:
        print("no reference stream given: the order of the numbers within the stream is not tested")
    for p in problems:
        print("PROBLEM:", p)
    print("PASS" if not problems else f"FAIL: {len(problems)} problems")
    return 0 if not problems else 1


def self_test():
    def stream(n, seed, length):                                    # one stream per patient, seeded by seed and patient number
        return np.stack([np.random.default_rng([seed, i]).random(length) for i in range(n)])

    def sound(n, seed):
        s = stream(n, seed, 12)
        return {"once": s[:, :8], "cycles": s[:, 8:]}

    def reuses_start(n, seed):                                      # the fault: the cycles start again at the first number
        s = stream(n, seed, 12)
        return {"once": s[:, :8], "cycles": s[:, :4]}

    def shared(n, seed):                                            # every patient draws from one stream
        s = np.random.default_rng(seed).random(12)
        return {"once": np.tile(s[:8], (n, 1)), "cycles": np.tile(s[8:], (n, 1))}

    def depends_on_n(n, seed):
        s = stream(n, seed + n, 12)
        return {"once": s[:, :8], "cycles": s[:, 8:]}

    def cycles_only(n, seed):                                       # sound, and draws nothing before the first cycle
        return {"once": np.empty((n, 0)), "cycles": stream(n, seed, 12)}

    def ignores_seed(n, seed):                                      # the seed changes nothing
        s = stream(n, 1, 12)
        return {"once": s[:, :8], "cycles": s[:, 8:]}

    def skips_one(n, seed):                                         # no number repeated, but one position is skipped
        s = stream(n, seed, 13)
        return {"once": s[:, :8], "cycles": s[:, 9:]}

    def some_stop(n, seed):                                         # sound: half the patients stop drawing after 10 numbers
        s = stream(n, seed, 12)
        s[::2, 10:] = np.nan
        return {"once": s[:, :8], "cycles": s[:, 8:]}

    def nothing_in_cycles(n, seed):                                 # the fault: only the numbers of the start are ever asked for
        s = stream(n, seed, 12)
        s[:, 8:] = np.nan
        return {"once": s[:, :8], "cycles": s[:, 8:]}

    def few_reach_the_end(n, seed):                                 # nearly every patient stops before the last position
        s = stream(n, seed, 12)
        s[5:, 11:] = np.nan
        return {"once": s[:, :8], "cycles": s[:, 8:]}

    def gap(n, seed):                                               # a number reported after the patient had stopped
        s = stream(n, seed, 12)
        s[::2, 9] = np.nan
        return {"once": s[:, :8], "cycles": s[:, 8:]}

    def stops_and_reuses(n, seed):                                  # patients stop, and those who go on reuse a number
        s = stream(n, seed, 12)
        s[:, 10] = s[:, 2]
        s[::2, 9:] = np.nan
        return {"once": s[:, :8], "cycles": s[:, 8:]}
    cases = [("a sound engine (must pass)", lambda: check(sound, stream, n=200), 0),
             ("a sound engine in which some patients stop drawing early (must pass)", lambda: check(some_stop, stream, n=200), 0),
             ("no number is drawn in the cycles (must fail)", lambda: check(nothing_in_cycles, stream, n=200), 1),
             ("too few patients draw the last numbers reported (must fail)", lambda: check(few_reach_the_end, stream, n=200), 1),
             ("a number reported after a gap (must fail)", lambda: check(gap, stream, n=200), 1),
             ("patients stop early, and the rest reuse a number (must fail)", lambda: check(stops_and_reuses, None, n=200), 1),
             ("a sound engine that draws nothing before its first cycle (must pass)", lambda: check(cycles_only, None, n=200), 0),
             ("the seed changes nothing (must fail)", lambda: check(ignores_seed, None, n=200), 1),
             ("the cycles reuse the numbers drawn at the start of life (must fail)", lambda: check(reuses_start, None, n=200), 1),
             ("all patients share one stream (must fail)", lambda: check(shared, None, n=200), 1),
             ("the numbers depend on the number of patients (must fail)", lambda: check(depends_on_n, None, n=200), 1),
             ("a position is skipped: found only with a reference stream (must fail)", lambda: check(skips_one, stream, n=200), 1),
             ("the same without a reference stream (passes: say so in the report)", lambda: check(skips_one, None, n=200), 0)]
    good = True
    for name, case, want in cases:
        print("---", name)
        good &= case() == want
    print("self-test:", "the check passes where it should and fails where it should" if good else "THE SELF-TEST FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv[1:] else check(used, REFERENCE))
