from main import Game
from input import InputState
from collections import defaultdict
import pygame
import sys
import random
from test_scenarios import scenarios
from profiling.profiler import PROFILER_RESULTS_PATH, write_profiler_results
from area_maps import area_maps
import time
import math
from statistics import mean
from pathlib import Path
import cProfile
import pstats
from viztracer import VizTracer
import gc


BENCHMARK_RESULTS_PATH = Path(__file__).resolve().parent / "benchmark_results.txt"


class Harness:
    """A semi-headless test harness for collecting metrics in repeatable, deterministic scenarios."""
    def __init__(self, scenario):
        # Initialization
        self.scenario = scenario
        random.seed(7840)   # Ensures all 'RNG' calls using random library are deterministic.
        self.game = Game()
        self.game.world.load_area(area_maps[scenario["area_map"]])
        self.game.world.load_enemies(scenario["enemy_positions"])
        self.mouse_pos = (0, 0)
        self.keys = set()
        self.mouse_buttons = [False, False, False]
        self.quit = False

        # Scripted Inputs and Events
        self.scripted_inputs = scenario["inputs"]
        self.script_syntax = { # Example references for how simulated inputs work.
            30: [("key_press", pygame.K_SPACE)],    # simulates pressing 'space'
            31: [("key_release", pygame.K_SPACE)],  # simulates releasing 'space'
            32: [("move_mouse", (250, 450))],       # moves mouse to screen pixels (250, 450)
            33: [("mouse_press", 0)],               # simulates pressing 'LMB'
            34: [("mouse_release", 0)],             # simulates releasing 'LMB'
            35: [("mouse_press", 2)],               # simulates pressing 'RMB'
            36: [("mouse_release", 2)],             # simulates releasing 'RMB'
            1000: [("quit", None)]                  # end test simulation
        }

        # Benchmarking
        self.tick_timings = []
        self.frame_timings = []


    def run(self, num_ticks=99999, visualize=True, debug=True, simulated_tps=60):
        for _ in range(num_ticks):
            if visualize:
                self.game.clock.tick(simulated_tps)
                self.game.fps= self.game.clock.get_fps()
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return

            tick = self.game.world.tick + 1
            input_state = self.get_scripted_input(tick)
            if input_state.quit or self.game.done:
                break
            if self.game.debug_mode:
                self.game.state.debug.process_debug_inputs(input_state)

            # Benchmark simulation loop
            start = time.perf_counter_ns()
            self.game.update_state(input_state)
            elapsed = time.perf_counter_ns() - start
            self.tick_timings.append(elapsed)

            if visualize:
                # Benchmark draw loop
                start = time.perf_counter_ns()
                self.game.draw(1)
                elapsed = time.perf_counter_ns() - start
                self.frame_timings.append(elapsed)
            else:
                self.game.world.world_camera.center_on(self.game.world.transform[self.game.world.player].cpos)



    def get_scripted_input(self, tick):
        keys_pressed = set()
        keys_released = set()
        mouse_pressed = set()
        mouse_released = set()
        inputs_this_tick = self.scripted_inputs.get(tick, [])
        for action, arg in inputs_this_tick:
            if action == "key_press":
                if arg not in self.keys:
                    keys_pressed.add(arg)
                self.keys.add(arg)

            elif action == "key_release":
                if arg in self.keys:
                    keys_released.add(arg)
                self.keys.discard(arg)

            elif action == "mouse_press":
                if self.mouse_buttons[arg] is False:
                    mouse_pressed.add(arg + 1)
                self.mouse_buttons[arg] = True

            elif action == "mouse_release":
                if self.mouse_buttons[arg] is True:
                    mouse_released.add(arg + 1)
                self.mouse_buttons[arg] = False

            elif action == "move_mouse":
                self.mouse_pos = arg

            elif action == "quit":
                self.quit = True


        return InputState(
            keys=defaultdict(bool, {key: True for key in self.keys}),
            keys_pressed=keys_pressed,
            keys_released=keys_released,
            mouse_buttons=tuple(self.mouse_buttons),
            mouse_pressed=mouse_pressed,
            mouse_released=mouse_released,
            mouse_pos=self.mouse_pos,
            quit=self.quit,
        )


def run_scenario(scenario, num_trials=1, num_ticks=3000, visualize=True,
                 debug=True, simulated_tps=300):
    """
    Runs a test scenario, collects metrics, and outputs reports after all trials have been completed.

    'scenario': The test scenario to run.
    'num_trials': How many times to run the scenario. Running more times gives a more normalized reading.
    'num_ticks': How many ticks to let the scenario run for. Functions as a manual stopping point.
    'visualize': 'True' runs the Game.draw function so you can see the scenario run. 'False' just performs the
    simulation logic while displaying a blank screen.
    'debug': Sets the value of game.debug_mode during the scenario.
    'simulated_tps': How many simulation ticks can run each second. Note that this is an upper bound; the real number
    of ticks ran each second is hardware constrained.
    """
    tick_timings = []
    frame_timings = []

    for trial in range(num_trials):
        harness = Harness(scenario=scenario)
        harness.game.debug_mode = debug
        harness.run(num_ticks=num_ticks, visualize=visualize, debug=debug, simulated_tps=simulated_tps)
        tick_timings.extend(harness.tick_timings)
        frame_timings.extend(harness.frame_timings)

    output_benchmark_results(tick_timings, frame_timings)


def output_benchmark_results(tick_timings, frame_timings):
    tick_timings = sorted(tick_timings)
    frame_timings = sorted(frame_timings)

    def percentile(samples, p):
        idx = math.ceil(p * len(samples)) - 1
        return samples[idx]

    tick_stats = {
        "total": sum(tick_timings),
        "avg": mean(tick_timings),
        "max": max(tick_timings),
        "99.9p": percentile(tick_timings, .999),
        "99p": percentile(tick_timings, .99),
        "95p": percentile(tick_timings, .95),
        "90p": percentile(tick_timings, .90),
        "50p": percentile(tick_timings, .50),
        "over_4ms": sum(t > 4_000_000 for t in tick_timings),
    }

    if frame_timings:
        frame_stats_ms = {
            "total": sum(frame_timings),
            "avg": mean(frame_timings),
            "max": max(frame_timings),
            "99.9p": percentile(frame_timings, .999),
            "99p": percentile(frame_timings, .99),
            "95p": percentile(frame_timings, .95),
            "90p": percentile(frame_timings, .90),
            "50p": percentile(frame_timings, .50),
            "%slow": sum(t > 6_000_000 for t in frame_timings),
        }

        frame_stats_fps = {
            "avg": 1_000_000_000_000_000 / mean(frame_timings),
            "max": 1_000_000_000_000_000 / max(frame_timings),
            "99.9p": 1_000_000_000_000_000 / percentile(frame_timings, .999),
            "99p": 1_000_000_000_000_000 / percentile(frame_timings, .99),
            "95p": 1_000_000_000_000_000 / percentile(frame_timings, .95),
            "90p": 1_000_000_000_000_000 / percentile(frame_timings, .90),
            "50p": 1_000_000_000_000_000 / percentile(frame_timings, .50),
            "%slow": sum(t > 6_000_000 for t in frame_timings),
        }

    with open(BENCHMARK_RESULTS_PATH, "w", encoding="utf-8") as file:
        file.write(f"\n{'=' * 90}\n")
        file.write(f"Simulation benchmark results\n")
        file.write(f"Total ticks recorded: {len(tick_timings)}\n")
        file.write(f"{'=' * 90}\n\n")
        file.write("AGGREGATE TIMINGS\n\n")

        file.write(
            f"{'':5}"
            f"{'100p':>9}"
            f"{'99.9p':>9}"
            f"{'99p':>9}"
            f"{'95p':>9}"
            f"{'90p':>9}"
            f"{'Med':>9}"
            f"{'Avg':>9}"
            f"{'Total':>9}"
            f"{'%Over4ms':>10}\n"
        )
        file.write(
            f"{'(ms)':5}"
            f"{tick_stats['max'] / 1_000_000:9.3f}"
            f"{tick_stats['99.9p'] / 1_000_000:9.3f}"
            f"{tick_stats['99p'] / 1_000_000:9.3f}"
            f"{tick_stats['95p'] / 1_000_000:9.3f}"
            f"{tick_stats['90p'] / 1_000_000:9.3f}"
            f"{tick_stats['50p'] / 1_000_000:9.3f}"
            f"{tick_stats['avg'] / 1_000_000:9.3f}"
            f"{tick_stats['total'] / 1_000_000:9.3f}"
            f"{100 * tick_stats['over_4ms'] / len(tick_timings):10.3f}\n"
        )

        if frame_timings:
            file.write(f"\n{'=' * 90}\n")
            file.write(f"Drawing benchmark results\n")
            file.write(f"Total frames recorded: {len(frame_timings)}\n")
            file.write(f"{'=' * 90}\n\n")
            file.write("AGGREGATE TIMINGS\n\n")

            file.write(
                f"{'':5}"
                f"{'100p':>9}"
                f"{'99.9p':>9}"
                f"{'99p':>9}"
                f"{'95p':>9}"
                f"{'90p':>9}"
                f"{'Med':>9}"
                f"{'Avg':>9}"
                f"{'%slow':>10}\n"
            )
            file.write(
                f"{'(ms)':5}"
                f"{frame_stats_ms['max'] / 1_000_000:9.3f}"
                f"{frame_stats_ms['99.9p'] / 1_000_000:9.3f}"
                f"{frame_stats_ms['99p'] / 1_000_000:9.3f}"
                f"{frame_stats_ms['95p'] / 1_000_000:9.3f}"
                f"{frame_stats_ms['90p'] / 1_000_000:9.3f}"
                f"{frame_stats_ms['50p'] / 1_000_000:9.3f}"
                f"{frame_stats_ms['avg'] / 1_000_000:9.3f}"
                f"{100 * frame_stats_ms['%slow'] / len(frame_timings):10.3f}\n"
            )
            file.write(
                f"{'(FPS)':3}"
                f"{frame_stats_fps['max'] / 1_000_000:9.1f}"
                f"{frame_stats_fps['99.9p'] / 1_000_000:9.1f}"
                f"{frame_stats_fps['99p'] / 1_000_000:9.1f}"
                f"{frame_stats_fps['95p'] / 1_000_000:9.1f}"
                f"{frame_stats_fps['90p'] / 1_000_000:9.1f}"
                f"{frame_stats_fps['50p'] / 1_000_000:9.1f}"
                f"{frame_stats_fps['avg'] / 1_000_000:9.1f}"
                f"{100 * frame_stats_fps['%slow'] / len(frame_timings):10.3f}\n\n"
            )
            file.write(f"Total draw time: {frame_stats_ms['total'] / 1_000_000_000:.2f} seconds")


if __name__ == '__main__':
    run_scenario(scenarios["open_chase"], num_trials=1, num_ticks=925, visualize=True, debug=True, simulated_tps=60)
    with open(PROFILER_RESULTS_PATH, "w", encoding="utf-8") as file:
        write_profiler_results(file, "open_chase", "Game.update_state", 2000)
    pygame.quit()
    sys.exit()