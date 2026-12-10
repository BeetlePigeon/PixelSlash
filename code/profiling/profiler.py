import time
import math
from statistics import mean
from pathlib import Path


timings = {}
game_state_object = None
PROFILER_RESULTS_PATH = Path(__file__).resolve().parent / "profiler_results.txt"


def clear_timings():
    timings.clear()


def timed(func):
    def wrapper(*args, **kwargs):
        if game_state_object is None:
            return func(*args, **kwargs)
        start = time.perf_counter_ns()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter_ns() - start
        tick = game_state_object.game.world.tick
        if tick not in timings:
            timings[tick] = {}
        if func.__qualname__ not in timings[tick]:
            timings[tick][func.__qualname__] = []
        timings[tick][func.__qualname__].append(elapsed)
        return result

    return wrapper


def percentile(samples, p):
    idx = math.ceil(p * len(samples)) - 1
    return samples[idx]


def aggregate_timings():
    aggregates = {}
    for tick, tick_timings in timings.items():
        for name, samples in tick_timings.items():
            if name not in aggregates:
                aggregates[name] = samples.copy()
            else:
                aggregates[name] += samples
    return aggregates


def get_aggregate_metrics(aggregates):
    metrics = {}
    for name, samples in aggregates.items():
        samples.sort()
        metrics[name] = {
            "n_calls": len(samples),
            "total": sum(samples),
            "avg": mean(samples),
            "max": max(samples),
            "90p": percentile(samples, .90),
            "95p": percentile(samples, .95),
            "99p": percentile(samples, .99),
            "99.9p": percentile(samples, .999),
        }
    return metrics


def get_worst_ticks(name, limit=10):
    results = []

    for tick, tick_timings in timings.items():
        if name in tick_timings:
            total = sum(tick_timings[name])
            results.append((tick, total))

    results.sort(key=lambda result: result[1], reverse=True)    # Sort by execution times in descending order
    return results[:limit]


def write_profiler_results(file, scenario_name=None, rank_by="Game.update_state", limit=10):
    aggregates = aggregate_timings()
    metrics = get_aggregate_metrics(aggregates)

    file.write(f"\n{'=' * 80}\n")
    if scenario_name:
        file.write(f"SCENARIO: {scenario_name}\n")
    else:
        file.write(f"Results captured from improvised gameplay session\n")
    file.write(f"Ticks per trial recorded: {len(timings)}\n")
    file.write(f"{'=' * 80}\n\n")
    file.write("AGGREGATE TIMINGS (ms)\n\n")

    file.write(
        f"{'Function':<40}"
        f"{'Calls':>8}"
        f"{'Max':>9}"
        f"{'99.9p':>9}"
        f"{'99p':>9}"
        f"{'95p':>9}"
        f"{'90p':>9}"
        f"{'Avg':>9}"
        f"{'Total':>10}\n"
    )

    for name, stats in sorted(metrics.items(), key=lambda item: item[1]["max"], reverse=True):
        file.write(
            f"{name:<40}"
            f"{stats['n_calls']:8d}"
            f"{stats['max'] / 1_000_000:9.3f}"
            f"{stats['99.9p'] / 1_000_000:9.3f}"
            f"{stats['99p'] / 1_000_000:9.3f}"
            f"{stats['95p'] / 1_000_000:9.3f}"
            f"{stats['90p'] / 1_000_000:9.3f}"
            f"{stats['avg'] / 1_000_000:9.3f}"
            f"{stats['total'] / 1_000_000:10.3f}\n"
        )

    worst_ticks = get_worst_ticks(rank_by, limit)
    if worst_ticks:
        file.write(f"\n\n{'=' * 80}\n")
        file.write("LONGEST PER-TICK TIMINGS\n")
        file.write(f"{'=' * 80}\n\n")

        for tick, total in get_worst_ticks(rank_by, limit):
            tick_timings = timings[tick]
            file.write(f"Tick {tick}: ({total / 1_000_000:5.3f}ms)\n")
            for name, samples in tick_timings.items():
                file.write(
                    f"    {name + ':':<40} "
                    f"calls={len(samples):<7d} "
                    f"total={sum(samples) / 1_000_000:5.3f}ms "
                    f"avg={mean(samples) / 1_000_000:5.3f}ms "
                    f"max={max(samples) / 1_000_000:5.3f}ms\n"
                )
            file.write('\n')

            clear_timings()