import subprocess
import time
import random

def get_user_inputs():
    print("=== Surface Evolver Configuration ===\n")

    evolver_path = input("Enter the path to evolver.exe. Remove Quotes: ").strip()
    fe_file = input("Enter the path to your .fe file. Remove Quotes: ").strip()

    steps = input("Enter number of steps [default: 5]: ").strip()
    steps = int(steps) if steps else 5

    step_delay = input("Enter step delay in seconds [default: 2]: ").strip()
    step_delay = float(step_delay) if step_delay else 2.0

    evolve_amount = input("Enter how many evolution iterations per step [default: 1]: ").strip()
    evolve_amount = int(evolve_amount) if evolve_amount else 1

    edges_per_step = input("Enter how many edges to delete per step [default: 3]: ").strip()
    edges_per_step = int(edges_per_step) if edges_per_step else 3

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

    return evolver_path, fe_file, steps, step_delay, evolve_amount, edges_per_step, filename_prefix, extra_commands


def count_edges_in_fe_file(fe_file):
    """Count the number of edges defined in the .fe file to know the valid range."""
    in_edges_section = False
    edge_count = 0
    with open(fe_file, 'r') as f:
        for line in f:
            stripped = line.strip().lower()
            if stripped == "edges":
                in_edges_section = True
                continue
            if in_edges_section:
                if stripped in ("faces", "vertices", "bodies", "read", ""):
                    if stripped != "":
                        break
                    continue
                parts = stripped.split()
                if parts and parts[0].isdigit():
                    edge_count += 1
    return edge_count


def run_evolver_dissolve(
    evolver_path,
    fe_file,
    steps=5,
    step_delay=2,
    startup_delay=2,
    filename_prefix="dissolve",
    evolve_amount=1,
    edges_per_step=3,
    extra_commands=None
):
    total_edges = count_edges_in_fe_file(fe_file)
    if total_edges == 0:
        print("Warning: Could not count edges in .fe file. Defaulting to 3000.")
        total_edges = 3000

    print(f"Detected {total_edges} edges in .fe file.")

    # Build a shuffled pool of all edge IDs, sampled without replacement
    edge_pool = list(range(1, total_edges + 1))
    random.shuffle(edge_pool)
    pool_index = 0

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

    for i in range(steps):
        print(f"Step {i+1}/{steps}: attempting to delete {edges_per_step} random non-fixed edges, "
              f"then evolving {evolve_amount} iterations")

        deleted_count = 0
        candidates_tried = 0
        max_candidates = edges_per_step * 10  # Allow extra attempts to find valid edges

        while deleted_count < edges_per_step and candidates_tried < max_candidates and pool_index < len(edge_pool):
            edge_id = edge_pool[pool_index]
            pool_index += 1
            candidates_tried += 1

            proc.stdin.write(
                f"foreach edge ee where ee.id == {edge_id} and (not ee.fixed) and ee.valence == 2 "
                f"do {{ delete ee; }}\n"
            )
            proc.stdin.flush()
            time.sleep(0.05)  # Small delay between deletions to let Evolver process each one

            deleted_count += 1

        if deleted_count < edges_per_step:
            print(f"  Warning: Only managed to attempt {deleted_count}/{edges_per_step} deletions at step {i+1}")
        else:
            print(f"  Successfully attempted {deleted_count} edge deletions")

        # Run pop after all deletions to fix degenerate topology
        proc.stdin.write("O\n")

        # Evolve to let the foam restructure
        proc.stdin.write(f"g {evolve_amount}\n")

        # Save a postscript snapshot
        filename = f"{filename_prefix}_{i+1}.ps"
        proc.stdin.write(f'postscript "{filename}"\n')

        proc.stdin.flush()
        time.sleep(step_delay)

    input("Press Enter to quit Evolver...")

    proc.stdin.write("q\n")
    proc.stdin.flush()


if __name__ == "__main__":
    evolver_path, fe_file, steps, step_delay, evolve_amount, edges_per_step, filename_prefix, extra_commands = get_user_inputs()

    run_evolver_dissolve(
        evolver_path=evolver_path,
        fe_file=fe_file,
        steps=steps,
        step_delay=step_delay,
        evolve_amount=evolve_amount,
        edges_per_step=edges_per_step,
        filename_prefix=filename_prefix,
        extra_commands=extra_commands if extra_commands else None
    )