import subprocess
import time
import random

def get_user_inputs():
    print("=== Surface Evolver 2D String Foam Coarsening ===\n")

    evolver_path = input("Enter the path to evolver.exe (no quotes): ").strip()
    fe_file = input("Enter the path to your .fe file (no quotes): ").strip()

    total_vertices = input("Enter the total number of vertices in your .fe file: ").strip()
    total_vertices = int(total_vertices)

    steps = input("Enter number of coarsening steps [default: 5]: ").strip()
    steps = int(steps) if steps else 5

    step_delay = input("Enter step delay in seconds [default: 2]: ").strip()
    step_delay = float(step_delay) if step_delay else 2.0

    evolve_amount = input("Enter evolution iterations per step [default: 50]: ").strip()
    evolve_amount = int(evolve_amount) if evolve_amount else 50

    filename_prefix = input("Enter a prefix for saved snapshots [default: foam]: ").strip()
    filename_prefix = filename_prefix if filename_prefix else "foam"

    print("\nEnter extra startup commands one per line.")
    print("Type 'done' or press Enter to skip.")
    extra_commands = []
    while True:
        cmd = input("  Command: ").strip()
        if cmd.lower() == "done" or cmd == "":
            break
        extra_commands.append(cmd)

    return evolver_path, fe_file, total_vertices, steps, step_delay, evolve_amount, filename_prefix, extra_commands


def send(proc, cmd, delay=0.5):
    proc.stdin.write(cmd + "\n")
    proc.stdin.flush()
    time.sleep(delay)


def run_foam_coarsening(
    evolver_path,
    fe_file,
    total_vertices,
    steps=5,
    step_delay=2,
    startup_delay=2,
    filename_prefix="foam",
    evolve_amount=50,
    extra_commands=None
):
    print("\nLaunching Surface Evolver...")
    proc = subprocess.Popen(
        [evolver_path, fe_file],
        stdin=subprocess.PIPE,
        text=True
    )

    time.sleep(startup_delay)

    if extra_commands:
        print("Sending startup commands...")
        for cmd in extra_commands:
            send(proc, cmd)

    
    # Skip fixed vertices — from your .fe file some vertices are FIXED (boundary)
    # We only want to collapse interior non-fixed vertices
    skipped = set()

    for i in range(steps):
        # Pick a random non-fixed interior vertex we haven't tried yet
        available = [v for v in range(1, total_vertices + 1) if v not in skipped]
        if not available:
            print("No more vertices available.")
            break

        vertex_id = random.choice(available)
        skipped.add(vertex_id)

        print(f"\nStep {i+1}/{steps}: collapsing vertex {vertex_id}")

        # Move this vertex onto its first neighbour — collapses one edge to zero length
        # Only acts if vertex is not fixed
        send(proc,
            f"foreach vertex vv where vv.id == {vertex_id} and not vv.fixed do {{"
            f" vv.x := vv.edge[1].vertex[2].x ;"
            f" vv.y := vv.edge[1].vertex[2].y"
            f" }}"
        )

        # 'o' is the string model pop command — detects the now-coincident
        # vertices and reconnects the topology cleanly
        send(proc, "o")

        # Recalc so energies are valid after topology change
        send(proc, "recalc")

        # Evolve to relax into new equilibrium
        print(f"  Evolving {evolve_amount} iterations...")
        send(proc, f"g {evolve_amount}", delay=1.0)

        filename = f"{filename_prefix}_{i+1}.ps"
        send(proc, f'postscript "{filename}"')
        print(f"  Saved: {filename}")

        time.sleep(step_delay)

    print("\nAll steps complete.")
    input("\nPress Enter to quit Evolver...")
    send(proc, "q")


if __name__ == "__main__":
    (
        evolver_path,
        fe_file,
        total_vertices,
        steps,
        step_delay,
        evolve_amount,
        filename_prefix,
        extra_commands
    ) = get_user_inputs()

    run_foam_coarsening(
        evolver_path=evolver_path,
        fe_file=fe_file,
        total_vertices=total_vertices,
        steps=steps,
        step_delay=step_delay,
        evolve_amount=evolve_amount,
        filename_prefix=filename_prefix,
        extra_commands=extra_commands if extra_commands else None
    )