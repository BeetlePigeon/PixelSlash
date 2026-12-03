import time
import math
from statistics import mean
from pprint import pprint


timings = {}
path_search_results = []


def timed(func):
    def wrapper(*args, **kwargs):
        if func.__name__ == "multigoal_a_star":
            world, actor, start, goals, central_tile, footprint, max_expansions, weight = args
            diagnostics = {
                "tick": world.tick,
                "start": start,
                "central_tile": central_tile,
                "max_expansions": max_expansions,
                "nodes_expanded": 0,
                "expansion_limit_reached": False,
                "weight": weight,
                "plus_dynamic": world.plus_dynamic_blockers.copy(),
                "plus_static": world.plus_static_blockers.copy(),
            }
            kwargs["diagnostics"] = diagnostics

        start = time.perf_counter_ns()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter_ns() - start
        if func.__name__ == "multigoal_a_star":
            diagnostics["path"] = result.copy() if result is not None else None
            path_search_results.append((diagnostics, elapsed))
        if func.__qualname__ not in timings:
            timings[func.__qualname__] = []
        timings[func.__qualname__].append(elapsed)
        return result

    return wrapper


def percentile(samples, p):
    samples.sort()
    idx = math.ceil(p * len(samples)) - 1
    return samples[idx]


def print_timings():
    for name, samples in timings.items():
        calls = len(samples)
        average = mean(samples)
        maximum = max(samples)
        ninetieth_percentile = percentile(samples, .90)
        ninety_fifth_percentile = percentile(samples, .95)
        ninety_ninth_percentile = percentile(samples, .99)
        ninety_nine_point_ninth_percentile = percentile(samples, .999)
        print(
            f"{name}:",
            f"calls={calls}",
            f"avg={average / 1_000_000:.3f} ms",
            f"max={maximum / 1_000_000:.3f} ms",
            f"90p={ninetieth_percentile / 1_000_000:.3f} ms",
            f"95p={ninety_fifth_percentile / 1_000_000:.3f} ms",
            f"99p={ninety_ninth_percentile / 1_000_000:.3f} ms",
            f"99.9p={ninety_nine_point_ninth_percentile / 1_000_000:.3f} ms",
        )


def clear_timings():
    timings.clear()


def write_path_search_results(file, scenario_name, limit=None):
    sorted_results = sorted(path_search_results, key=lambda item: item[1], reverse=True)

    if limit is not None:
        sorted_results = sorted_results[:limit]

    file.write(f"\n{'=' * 80}\n")
    file.write(f"SCENARIO: {scenario_name}\n")
    file.write(f"Total path searches: {len(sorted_results)}\n")
    file.write(f"{'=' * 80}\n\n")

    for i, (diagnostics, elapsed) in enumerate(sorted_results, start=1):
        file.write(f"Search #{i}\n")
        file.write(f"Elapsed: {elapsed / 1_000_000:.3f} ms\n")

        pprint(diagnostics, stream=file, width=100,
               sort_dicts=False, compact=True)

        file.write(f"\n{'-' * 80}\n\n")