import hashlib, multiprocessing as mp, os, platform, time

def work(n):
    h = b"compute-lab"
    for _ in range(n):
        h = hashlib.sha256(h).digest()
    return h.hex()

def main():
    print("cpu:", platform.processor() or "x86_64")
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    print("model:", line.split(":", 1)[1].strip()); break
    except OSError:
        pass
    print("cores:", os.cpu_count())
    import sys; N = int(sys.argv[1]) if len(sys.argv) > 1 else 60000
    t0 = time.time(); work(N); t1 = time.time()
    print(f"single-core: {N} chained sha256 in {t1-t0:.2f}s")
    with mp.Pool(4) as p:
        t2 = time.time(); p.map(work, [N]*4); t3 = time.time()
    print(f"4-parallel: 4x{N} in {t3-t2:.2f}s (throughput x{(4*(t1-t0))/(t3-t2):.1f} vs single)")

if __name__ == "__main__":
    main()
