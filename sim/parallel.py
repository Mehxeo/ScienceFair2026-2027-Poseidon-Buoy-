"""One place to decide how many CPU cores the campaigns use.
Colab: set os.environ["POSEIDON_WORKERS"] in the notebook (defaults to all cores).
'spawn' start method: safe after numerical libraries have started threads (fork can deadlock)."""
import os, multiprocessing as mp


def workers():
    return max(1, int(os.environ.get("POSEIDON_WORKERS", os.cpu_count() or 2)))


def pool():
    return mp.get_context("spawn").Pool(workers())
