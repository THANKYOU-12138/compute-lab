# compute-lab

External compute channel for make.fun builds. Heavy batch work (engine
self-play tuning, parameter sweeps, solver stress tests, large-scale
fuzzing) runs here on GitHub Actions runners instead of the small Muse VM.

## How a job runs

1. Put a self-contained script in `jobs/` (no secrets, no credentials —
   this repo is public).
2. Dispatch: `gh workflow run compute.yml -f script=<name.py> -f args="<args>"`
3. Results land in `results/output.txt` and are uploaded as a run artifact:
   `gh run download <run-id>`.

Runner: ubuntu-latest, public-repo Actions (free, standard limits:
6 h per job, parallel jobs allowed).
