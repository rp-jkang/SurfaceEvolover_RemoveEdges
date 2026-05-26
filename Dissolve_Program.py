import subprocess
import time

def run_evolver_dissolve(
    evolver_path,
    fe_file,
    steps=5,
    step_delay=2,
    startup_delay=2,
    filename_prefix="dissolve",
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

    for i in range(steps):
        print(f"Step {i+1}/{steps}: dissolving a non-fixed edge")
    proc.stdin.write(
        "foreach edge ee where (not ee.fixed) and (random < 0.5) do { dissolve ee; break; }\n")        
    proc.stdin.write("g1\n")

    filename = f"{filename_prefix}_{i+1}.ps"
    proc.stdin.write(f'postscript "{filename}"\n')

    proc.stdin.flush()
    time.sleep(step_delay)

    input("Press Enter to quit Evolver...")

    proc.stdin.write("q\n")
    proc.stdin.flush()


# ✅ Call is now OUTSIDE the function (no leading indentation)
run_evolver_dissolve(
    evolver_path=r"C:\Software\Surface_Evolver\evolver.exe",
    fe_file=r"C:\Software\Surface_Evolver\Project_fe\SquareThing-Copy.fe",
    steps=5,
    step_delay=2,
    extra_commands=["s","q"]
)