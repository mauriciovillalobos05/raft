"""Pure timing/statistics helpers and host metadata for opt-in evaluations."""
from functools import lru_cache
import hashlib
import math
import os
import platform
import random
import resource
import socket
import ssl
import statistics
import subprocess
import sys


def timer_draw(seed, block, node, minimum_ms, maximum_ms, *, term=None):
    """Reproducible draw independent of heartbeat/reset counts.

    Omit term to reproduce legacy v1 results. V2 varies by current Raft term,
    so failed elections do not indefinitely reuse a nearly tied pair of draws.
    """
    if not 0 < minimum_ms <= maximum_ms or block < 1:
        raise ValueError('positive timeout range and block required')
    if term is not None and (not isinstance(term, int) or term < 0):
        raise ValueError('nonnegative integer term required')
    key = (f'raft-timer-v1:{seed}:{block}:{node}' if term is None else
           f'raft-timer-v2:{seed}:{block}:{node}:{term}')
    digest = hashlib.sha256(key.encode()).digest()
    fraction = int.from_bytes(digest[:8], 'big') / 2**64
    return minimum_ms + (maximum_ms - minimum_ms) * fraction


def percentile(values, fraction):
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lo = int(position)
    return ordered[lo] + (ordered[min(lo + 1, len(ordered) - 1)] - ordered[lo]) * (position - lo)


@lru_cache(maxsize=128)
def t_critical(df):
    """Student t .975 quantile by Simpson integration and bisection (no SciPy)."""
    if df < 1:
        raise ValueError('positive degrees of freedom required')
    coefficient = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    def mass(x):
        n = 4096
        step = x / n
        def density(y):
            return coefficient * (1 + y * y / df) ** (-(df + 1) / 2)
        total = density(0) + density(x)
        total += sum((4 if i % 2 else 2) * density(i * step) for i in range(1, n))
        return total * step / 3
    low, high = 0., 16.
    for _ in range(48):
        middle = (low + high) / 2
        if mass(middle) < .475:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def paired_intervals(values, seed, draws=10000):
    values = list(values)
    if len(values) < 2:
        return {'n': len(values), 'mean': statistics.mean(values) if values else None,
                't_95': None, 'bootstrap_95': None}
    mean = statistics.mean(values)
    half = t_critical(len(values) - 1) * statistics.stdev(values) / math.sqrt(len(values))
    rng = random.Random(seed)
    means = [statistics.mean(rng.choices(values, k=len(values))) for _ in range(draws)]
    return {'n': len(values), 'mean': mean, 't_95': [mean - half, mean + half],
            'bootstrap_95': [percentile(means, .025), percentile(means, .975)],
            'bootstrap_seed': seed, 'bootstrap_resamples': draws, 'raw_differences': values}


def command_output(command):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=5)
        return {'value': result.stdout.strip(), 'error': result.stderr.strip(), 'returncode': result.returncode}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {'value': None, 'error': str(exc)}


def environment(background_note):
    result = {'python': sys.version, 'openssl': ssl.OPENSSL_VERSION,
              'os': platform.platform(), 'machine': platform.machine(),
              'logical_cores': os.cpu_count(), 'background_load_note': background_note,
              'load_average': os.getloadavg(), 'fd_limits': resource.getrlimit(resource.RLIMIT_NOFILE),
              'thermal_throttling': 'not measured'}
    if sys.platform == 'darwin':
        for key, command in {'cpu': ['sysctl', '-n', 'machdep.cpu.brand_string'],
                             'ram_bytes': ['sysctl', '-n', 'hw.memsize'],
                             'physical_cores': ['sysctl', '-n', 'hw.physicalcpu'],
                             'os_version': ['sw_vers'], 'power_state': ['pmset', '-g', 'batt']}.items():
            result[key] = command_output(command)
    else:
        result['cpu'] = platform.processor()
        result['ram_bytes'] = os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
        result['power_state'] = {'value': None, 'error': 'not measured on this platform'}
    return result


def preflight():
    """Check seven simultaneous listeners (five nodes plus two relays)."""
    sockets = []
    try:
        for _ in range(7):
            listener = socket.socket()
            sockets.append(listener)
            listener.bind(('127.0.0.1', 0))
            listener.listen()
        return {'listeners': [s.getsockname() for s in sockets],
                'fd_limits': resource.getrlimit(resource.RLIMIT_NOFILE),
                'note': 'Listener feasibility only; five-process capacity is measured by smoke trials.'}
    finally:
        for listener in sockets:
            listener.close()
