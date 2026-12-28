"""Run one command, print wall time and the largest memory of any child process. Usage: python measure.py LOG -- COMMAND ..."""
import resource, subprocess, sys, time
log, cmd = sys.argv[1], sys.argv[sys.argv.index('--') + 1:]
t = time.time()
with open(log, 'w') as f:
    code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
with open(log, 'a') as f:
    f.write(f'\nMEASURED exit={code} wall_s={time.time() - t:.1f} peak_rss_mb={peak:.0f}\n')
sys.exit(code)
