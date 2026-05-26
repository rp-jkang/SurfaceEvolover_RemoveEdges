import subprocess
import time
import random

def get_user_inputs():
    print("=== Surface Evolver Configuration ===\n")

    evolver_path = input("Enter the path to evolver.exe. Remove Quotes: ").strip()
    fe_file = input("Enter the path to your .fe file. Remove Quotes: ").strip()

    total_edges = input("Enter the total number of edges in your .fe file: ").strip()
    total_edges = int(total_edges)

    steps = input("Enter number of steps [default: 5]: ").strip()
    steps = int(steps) if steps else 5

    step_delay = input("Enter step delay in seconds [default: 2]: ").strip()
    step_delay = float(step_delay) if step_delay else 2.0

    evolve_amount = input("Enter how many evolution iterations per step [default: 1]: ").strip()
    evolve_amount = int(evolve_amount) if evolve_amount else 1

    filename_prefix = input("Enter a prefix for saved snapshots [default: dissolve]: ").strip()
    filename_prefix = filename_prefix if filename_prefix else "dissolve"

    print("Enter extra commands one per line (e.g. 's' press enter, 'q' press enter).")
    print("Type 'done' when finished, or just press Enter to skip.")
    extra_commands = []
    while True:
        cmd = input("  Command: ").strip()
        if cmd.lower() == "done" or cmd == "":
            break
        extra_commands.append(cmd)

    return evolver_path, fe_file, total_edges, steps, step_delay, evolve_amount, filename_prefix, extra_commands


def run_evolver_dissolve(
    evolver_path,
    fe_file,
    total_edges,
    steps=5,
    step_delay=2,
    startup_delay=2,
    filename_prefix="dissolve",
    evolve_amount=1,
    extra_commands=None
):
    proc = subprocess.Popen(
        [evolver_path, fe_file],
        stdin=subprocess.PIPE,
        text=True
    )

    time.sleep(startup_delay)

    if extra_commands:
        for cmd in extra_commands:
            proc.stdin.write(cmd + "\n")
        proc.stdin.flush()

    dissolved = set()  # Track which edge IDs we've already dissolved

    for i in range(steps):
        # Pick a random edge ID we haven't dissolved yet
        available = [e for e in range(1, total_edges + 1) if e not in dissolved]
        if not available:
            print("No more edges available to dissolve.")
            break

        edge_id = random.choice(available)
        dissolved.add(edge_id)

        print(f"Step {i+1}/{steps}: attempting to dissolve edge {edge_id}, then evolving {evolve_amount} iterations")

        # Only dissolve if it's not fixed and has valence 2 — the 'where' guard prevents errors on bad picks
        proc.stdin.write(
            f"foreach edge ee where ee.id == {edge_id} and (valence == 2) and (not ee.fixed) do {{ dissolve ee }}\n"
        )

        proc.stdin.write(f"g {evolve_amount}\n")

        filename = f"{filename_prefix}_{i+1}.ps"
        proc.stdin.write(f'postscript "{filename}"\n')

        proc.stdin.flush()
        time.sleep(step_delay)

    input("Press Enter to quit Evolver...")

    proc.stdin.write("q\n")
    proc.stdin.flush()


if __name__ == "__main__":
    evolver_path, fe_file, total_edges, steps, step_delay, evolve_amount, filename_prefix, extra_commands = get_user_inputs()

    run_evolver_dissolve(
        evolver_path=evolver_path,
        fe_file=fe_file,
        total_edges=total_edges,
        steps=steps,
        step_delay=step_delay,
        evolve_amount=evolve_amount,
        filename_prefix=filename_prefix,
        extra_commands=extra_commands if extra_commands else None
    )