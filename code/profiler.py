import time
import math
from statistics import mean


timings = {}
game_state_object = None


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


def clear_timings():
    timings.clear()


def write_profiler_results(file, scenario_name=None):
    aggregates = aggregate_timings()
    metrics = get_aggregate_metrics(aggregates)

    file.write(f"\n{'=' * 80}\n")
    if scenario_name:
        file.write(f"SCENARIO: {scenario_name}\n")
    else:
        file.write(f"Results captured from improvised gameplay session.")
    file.write(f"Total ticks recorded: {len(timings)}\n")
    file.write(f"{'=' * 80}\n\n")
    file.write("AGGREGATE TIMINGS\n\n")

    for name, stats in metrics.items():
        file.write(
            f"{name}: "
            f"calls={stats['n_calls']} "
            f"total={stats['total'] / 1_000_000:.3f} ms, "
            f"avg={stats['avg'] / 1_000_000:.3f} ms, "
            f"max={stats['max'] / 1_000_000:.3f} ms, "
            f"90p={stats['90p'] / 1_000_000:.3f} ms, "
            f"95p={stats['95p'] / 1_000_000:.3f} ms, "
            f"99p={stats['99p'] / 1_000_000:.3f} ms, "
            f"99.9p={stats['99.9p'] / 1_000_000:.3f} ms\n"
        )

    file.write(f"\n{'=' * 80}\n")
    file.write("PER-TICK TIMINGS\n")
    file.write(f"{'=' * 80}\n\n")

    for tick, tick_timings in sorted(timings.items()):
        file.write(f"Tick {tick}:\n")
        for name, samples in tick_timings.items():
            file.write(
                f"    {name}: "
                f"calls={len(samples)}, "
                f"total={sum(samples) / 1_000_000:.3f} ms, "
                f"avg={mean(samples) / 1_000_000:.3f} ms, "
                f"max={max(samples) / 1_000_000:.3f} ms\n"
            )
        file.write('\n')

    clear_timings()