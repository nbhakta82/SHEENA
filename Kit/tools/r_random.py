"""R's default random number generator, reproduced in Python.

A legacy model written in R draws its patients and its chance events with `set.seed`, `runif` and `sample`.
Reproducing that sequence lets a rebuilt engine replay a legacy run with the same patients and the same chance
events, so the two can be compared patient by patient instead of on averages.

    r = RStream(seed)          # set.seed(seed)
    r.runif(n)                 # runif(n)
    r.sample_int(k, n)         # sample(k, n, replace = TRUE), k up to 32768, in R 3.6 or later
    r.sample_int(k, n, before_r36=True)        # the same in R before 3.6

Covers R's default generator (Mersenne-Twister, inversion). `sample` changed in R 3.6: say which R the legacy
run used. Before relying on it for a model, compare a column of random numbers the legacy run saved with the same
column regenerated here.

Also reproduces, draw for draw, R's default normal (inversion), gamma, beta and probability sampling:

    r.rdunif(n, b, a)          # purrr::rdunif(n, b, a)   (purrr 0.3.4 and 1.x have the same code)
    r.rnorm(n, mean, sd)       # rnorm(n, mean, sd)
    r.rgamma(n, shape, scale)  # rgamma(n, shape, scale = scale)
    r.rbeta(n, shape1, shape2) # rbeta(n, shape1, shape2)
    r.sample_prob(k, size, prob)               # sample.int(k, size, replace = TRUE, prob = prob)
    qnorm(p)                   # qnorm(p), lower tail

These follow R's C sources (src/nmath/snorm.c, qnorm.c, sexp.c, rgamma.c, rbeta.c; src/main/random.c), which are
the same in R 3.5 and R 4.5 for the values reachable here. Their floating-point results depend on how R was compiled:
a build that fuses multiply-adds (one rounding for a*b + c) gives results that differ in the last bits, and an
accept/reject step can then go the other way. RStream(seed, fma=True) reproduces such a build. The conda-forge
R 4.5.3 for Apple silicon fuses; R 3.5.1 for Intel Macs does not (see reference/r_random/README.md).
exp, log and expm1 come from the computer's math library, which can differ from the one R used in the last bit:
a few gamma and beta draws can then differ in their last bits. To replay exactly, a project stores R's own results
for these functions and uses them in place of the computer's. Store R's result at every argument the replay uses, not
only where R and this computer disagree: a table of the disagreements alone passes on the computer that made it and
fails on another (the hemophilia B check failed on a cluster's Linux by one last bit in four beta draws; see
playbooks/5-verify.md, "Exact checks against stored values").
Arguments that R would reject (NA, negative sd) give NaN here without a warning.
The check that compares this file with values drawn by real R, the R script that makes those values, and the notes
(README.md) are kept with the hemophilia B worked example (checks/fast/04_r_random.py, reference/r_random/). A project
that relies on this file copies them and runs the check; with another R version, it makes the values again first.
Needs numpy.
"""
import math
import numpy as np


_I2_32M1 = 2.328306437080797e-10          # 1 / (2^32 - 1), R's i2_32m1
_BIG = 134217728.0                         # 2^27, in R's norm_rand (inversion)
_DBL_MAX = 1.7976931348623157e308
_EXPMAX = 1024 * 0.693147180559945309417232121458   # DBL_MAX_EXP * M_LN2 in rbeta.c


def _mul_add(a, b, c):
    return a * b + c


def _fma_exact(a, b, c):
    from fractions import Fraction
    return float(Fraction(a) * Fraction(b) + Fraction(c))


def _find_fma():
    """A correctly rounded fused multiply-add: math.fma (Python 3.13+), else the C library's, else exact fractions."""
    if hasattr(math, "fma"):
        return math.fma
    try:
        import ctypes
        import ctypes.util
        f = ctypes.CDLL(ctypes.util.find_library("m") or None).fma
        f.restype = ctypes.c_double
        f.argtypes = [ctypes.c_double] * 3
        tests = [(1 + 2.0 ** -30, 1 - 2.0 ** -30, -1.0), (0.1, 10.0, -1.0), (1.0 / 3, 3.0, -1.0), (2.5, -0.3, 0.75)]
        if all(f(*t) == _fma_exact(*t) for t in tests) and f(*tests[0]) != _mul_add(*tests[0]):
            return f
    except Exception:
        pass
    return _fma_exact


_fma = _find_fma()

# AS 241 coefficients as written in R's qnorm.c, highest power first.
_QN_A = (2509.0809287301226727, 33430.575583588128105, 67265.770927008700853, 45921.953931549871457,
         13731.693765509461125, 1971.5909503065514427, 133.14166789178437745, 3.387132872796366608)
_QN_B = (5226.495278852854561, 28729.085735721942674, 39307.89580009271061, 21213.794301586595867,
         5394.1960214247511077, 687.1870074920579083, 42.313330701600911252, 1.)
_QN_C = (7.7454501427834140764e-4, .0227238449892691845833, .24178072517745061177, 1.27045825245236838258,
         3.64784832476320460504, 5.7694972214606914055, 4.6303378461565452959, 1.42343711074968357734)
_QN_D = (1.05075007164441684324e-9, 5.475938084995344946e-4, .0151986665636164571966, .14810397642748007459,
         .68976733498510000455, 1.6763848301838038494, 2.05319162663775882187, 1.)
_QN_E = (2.01033439929228813265e-7, 2.71155556874348757815e-5, .0012426609473880784386, .026532189526576123093,
         .29656057182850489123, 1.7848265399172913358, 5.4637849111641143699, 6.6579046435011037772)
_QN_F = (2.04426310338993978564e-15, 1.4215117583164458887e-7, 1.8463183175100546818e-5, 7.868691311456132591e-4,
         .0148753612908506148525, .13692988092273580531, .59983220655588793769, 1.)


def _horner(coef, r, F):
    v = F(r, coef[0], coef[1])
    for c in coef[2:]:
        v = F(v, r, c)
    return v


def qnorm(p, mean=0.0, sd=1.0, fma=False):
    """qnorm(p, mean, sd): R's qnorm5 (Wichura's AS 241), lower tail, p not on the log scale. Same in R 3.5 and 4.5
    for p above 1e-300 (R 4.3 changed only the far tail)."""
    F = _fma if fma else _mul_add
    p, mu, sigma = float(p), float(mean), float(sd)
    if math.isnan(p) or math.isnan(mu) or math.isnan(sigma):
        return p + mu + sigma
    if p < 0.0 or p > 1.0 or sigma < 0.0:
        return math.nan
    if p == 0.0:
        return -math.inf
    if p == 1.0:
        return math.inf
    if sigma == 0.0:
        return mu
    q = p - 0.5
    if abs(q) <= .425:
        r = F(-q, q, .180625)
        val = q * _horner(_QN_A, r, F) / _horner(_QN_B, r, F)
    else:
        r = (0.5 - p + 0.5) if q > 0 else p
        r = math.sqrt(-math.log(r))
        if r <= 5.:
            r += -1.6
            val = _horner(_QN_C, r, F) / _horner(_QN_D, r, F)
        elif r <= 27.:
            r += -5.
            val = _horner(_QN_E, r, F) / _horner(_QN_F, r, F)
        else:
            raise ValueError("qnorm: p below 1e-300 is not covered (R 3.5 and R 4.3+ differ there)")
        if q < 0.0:
            val = -val
    return F(sigma, val, mu)


def _recycle(x, n):
    a = np.atleast_1d(np.asarray(x, dtype=np.float64))
    if n > 0 and len(a) == 0:
        raise ValueError("a parameter vector is empty")
    return [float(a[i % len(a)]) for i in range(n)]


# q[k-1] = sum(log(2)^k / k!), k = 1..16, as in R's sexp.c
_EXP_Q = (0.6931471805599453, 0.9333736875190459, 0.9888777961838675, 0.9984959252914960, 0.9998292811061389,
          0.9999833164100727, 0.9999985691438767, 0.9999998906925558, 0.9999999924734159, 0.9999999995283275,
          0.9999999999728814, 0.9999999999985598, 0.9999999999999289, 0.9999999999999968, 0.9999999999999999,
          1.0000000000000000)

# rgamma.c constants
_G_SQRT32 = 5.656854
_G_EXP_M1 = 0.36787944117144232159
_G_Q = (2.424e-4, 2.4511e-4, -7.388e-5, 0.00144121, 0.00801191, 0.02083148, 0.04166669)   # q7 .. q1
_G_A = (0.1233795, -0.1367177, 0.1423657, -0.1662921, 0.2000062, -0.250003, 0.3333333)     # a7 .. a1


def _revsort(a, ib):
    """R's revsort (src/main/sort.c): heapsort a into descending order, permuting ib alongside. In place."""
    n = len(a)
    if n <= 1:
        return
    a.insert(0, None)
    ib.insert(0, None)
    l = (n >> 1) + 1
    ir = n
    while True:
        if l > 1:
            l -= 1
            ra = a[l]
            ii = ib[l]
        else:
            ra = a[ir]
            ii = ib[ir]
            a[ir] = a[1]
            ib[ir] = ib[1]
            ir -= 1
            if ir == 1:
                a[1] = ra
                ib[1] = ii
                break
        i = l
        j = l << 1
        while j <= ir:
            if j < ir and a[j] > a[j + 1]:
                j += 1
            if ra > a[j]:
                a[i] = a[j]
                ib[i] = ib[j]
                i = j
                j += j
            else:
                j = ir + 1
        a[i] = ra
        ib[i] = ii
    del a[0]
    del ib[0]


class RStream:
    def __init__(self, seed, fma=False):
        s = np.uint32(int(seed) & 0xFFFFFFFF)
        m, one = np.uint32(69069), np.uint32(1)
        with np.errstate(over="ignore"):
            for _ in range(50):                       # R's initial scrambling
                s = m * s + one
            key = np.empty(625, dtype=np.uint32)
            for j in range(625):
                s = m * s + one
                key[j] = s
        bg = np.random.MT19937()
        bg.state = {"bit_generator": "MT19937", "state": {"key": key[1:], "pos": 624}}
        self._bg = bg
        self._fma = bool(fma)
        self._F = _fma if fma else _mul_add
        # R keeps these between calls as static variables in rgamma.c and rbeta.c.
        self._gamma_state = {"aa": 0.0, "aaa": 0.0, "s": 0.0, "s2": 0.0, "d": 0.0,
                             "q0": 0.0, "b": 0.0, "si": 0.0, "c": 0.0}
        self._beta_state = {"olda": -1.0, "oldb": -1.0, "beta": 0.0, "gamma": 0.0,
                            "delta": 0.0, "k1": 0.0, "k2": 0.0}

    def runif(self, n):
        """runif(n): one 32-bit draw per number, as R does."""
        u = self._bg.random_raw(int(n)).astype(np.float64) * 2.3283064365386963e-10
        u[u <= 0.0] = 0.5 * 2.328306437080797e-10
        u[1.0 - u <= 0.0] = 1.0 - 0.5 * 2.328306437080797e-10
        return u

    def sample_int(self, k, n, before_r36=False):
        """sample(k, n, replace = TRUE): values 1..k. R 3.6 and later reject and redraw (k up to 32768 here:
        above that R draws two 16-bit pieces per try and this does not);
        R before 3.6 took floor(k * runif)."""
        if before_r36:
            return np.floor(k * self.runif(n)).astype(np.int64) + 1
        bits = int(np.ceil(np.log2(k)))
        mask = (1 << bits) - 1
        out = np.empty(int(n), dtype=np.int64)
        filled = 0
        while filled < n:
            need = int((n - filled) * 1.7) + 16
            start = self._bg.state
            v = np.floor(self.runif(need) * 65536).astype(np.int64) & mask
            ok = np.flatnonzero(v < k)
            if len(ok) >= n - filled:                 # enough: rewind and consume exactly what R consumed
                used = ok[n - filled - 1] + 1
                out[filled:] = v[ok[: n - filled]] + 1
                self._bg.state = start
                self._bg.random_raw(int(used))
                filled = n
            else:
                out[filled: filled + len(ok)] = v[ok] + 1
                filled += len(ok)
        return out

    # ---- scalar building blocks, consuming the stream exactly as R's C code does ----

    def _unif(self):
        x = self._bg.random_raw() * 2.3283064365386963e-10
        if x <= 0.0:
            return 0.5 * _I2_32M1
        if 1.0 - x <= 0.0:
            return 1.0 - 0.5 * _I2_32M1
        return x

    def _unif_index(self, dn, before_r36):
        """R_unif_index(dn): an integer in 0..dn-1."""
        if before_r36:
            return math.floor(dn * self._unif())
        if dn <= 0:
            return 0
        bits = int(math.ceil(math.log2(dn)))
        while True:
            v = 0
            for _ in range(0, bits + 1, 16):
                v = 65536 * v + int(math.floor(self._unif() * 65536))
            v &= (1 << bits) - 1
            if dn > v:
                return v

    def _exp_rand(self):
        """exp_rand(): standard exponential, Ahrens & Dieter (1972), src/nmath/sexp.c."""
        q = _EXP_Q
        a = 0.0
        u = self._unif()
        while u <= 0.0 or u >= 1.0:
            u = self._unif()
        while True:
            u += u
            if u > 1.0:
                break
            a += q[0]
        u -= 1.0
        if u <= q[0]:
            return a + u
        i = 0
        ustar = self._unif()
        umin = ustar
        while True:
            ustar = self._unif()
            if umin > ustar:
                umin = ustar
            i += 1
            if not u > q[i]:
                break
        return self._F(umin, q[0], a)

    def _norm_rand(self):
        """norm_rand() with normal.kind = "Inversion": two uniforms per draw."""
        u = self._unif()
        u = float(int(_BIG * u)) + self._unif()
        return qnorm(u / _BIG, fma=self._fma)

    def _rgamma1(self, a, scale):
        """One draw of R's rgamma(a, scale), src/nmath/rgamma.c."""
        F = self._F
        if math.isnan(a) or math.isnan(scale):
            return math.nan
        if a <= 0.0 or scale <= 0.0:
            if scale == 0.0 or a == 0.0:
                return 0.0
            return math.nan
        if math.isinf(a) or math.isinf(scale):
            return math.inf

        if a < 1.0:                                   # GS algorithm (Ahrens & Dieter 1974)
            e = F(_G_EXP_M1, a, 1.0)
            while True:
                p = e * self._unif()
                if p >= 1.0:
                    x = -math.log((e - p) / a)
                    if self._exp_rand() >= (1.0 - a) * math.log(x):
                        break
                else:
                    x = math.exp(math.log(p) / a)
                    if self._exp_rand() >= x:
                        break
            return scale * x

        g = self._gamma_state                          # GD algorithm (Ahrens & Dieter 1982)
        if a != g["aa"]:
            g["aa"] = a
            g["s2"] = a - 0.5
            g["s"] = math.sqrt(g["s2"])
            g["d"] = F(-g["s"], 12.0, _G_SQRT32)
        s, s2, d = g["s"], g["s2"], g["d"]

        t = self._norm_rand()
        x = F(0.5, t, s)
        ret_val = x * x
        if t >= 0.0:
            return scale * ret_val

        u = self._unif()
        if d * u <= t * t * t:
            return scale * ret_val

        if a != g["aaa"]:
            g["aaa"] = a
            r = 1.0 / a
            g["q0"] = _horner(_G_Q, r, F) * r
            if a <= 3.686:
                g["b"] = F(0.178, s2, 0.463 + s)
                g["si"] = 1.235
                g["c"] = F(0.16, s, 0.195 / s - 0.079)
            elif a <= 13.022:
                g["b"] = F(0.0076, s2, 1.654)
                g["si"] = 1.68 / s + 0.275
                g["c"] = 0.062 / s + 0.024
            else:
                g["b"] = 1.77
                g["si"] = 0.75
                g["c"] = 0.1515 / s
        q0, b, si, c = g["q0"], g["b"], g["si"], g["c"]

        def quotient(t):
            v = t / (s + s)
            if abs(v) <= 0.25:
                return F(0.5 * t * t * _horner(_G_A, v, F), v, q0)
            return F(s2 + s2, math.log(1.0 + v), F(0.25 * t, t, F(-s, t, q0)))

        if x > 0.0:
            q = quotient(t)
            if math.log(1.0 - u) <= q:
                return scale * ret_val

        while True:
            e = self._exp_rand()
            u = self._unif()
            u = u + u - 1.0
            t = F(-si, e, b) if u < 0.0 else F(si, e, b)
            if t >= -0.71874483771719:
                q = quotient(t)
                if q > 0.0:
                    w = math.expm1(q)
                    if c * abs(u) <= w * math.exp(F(-(0.5 * t), t, e)):
                        break
        x = F(0.5, t, s)
        return scale * x * x

    def _vw(self, u1, beta, AA):
        v = beta * math.log(u1 / (1.0 - u1))
        if v <= _EXPMAX:
            try:
                w = AA * math.exp(v)
            except OverflowError:
                w = math.inf
            if not math.isfinite(w):
                w = _DBL_MAX
        else:
            w = _DBL_MAX
        return v, w

    def _rbeta1(self, aa, bb):
        """One draw of R's rbeta(aa, bb), src/nmath/rbeta.c (Cheng 1978, algorithms BB and BC)."""
        F = self._F
        if math.isnan(aa) or math.isnan(bb) or aa < 0.0 or bb < 0.0:
            return math.nan
        if math.isinf(aa) and math.isinf(bb):
            return 0.5
        if aa == 0.0 and bb == 0.0:
            return 0.0 if self._unif() < 0.5 else 1.0
        if math.isinf(aa) or bb == 0.0:
            return 1.0
        if math.isinf(bb) or aa == 0.0:
            return 0.0

        st = self._beta_state
        qsame = st["olda"] == aa and st["oldb"] == bb
        if not qsame:
            st["olda"], st["oldb"] = aa, bb
        a = aa if aa < bb else bb
        b = bb if aa < bb else aa
        alpha = a + b

        if a <= 1.0:                                   # algorithm BC
            if not qsame:
                st["beta"] = 1.0 / a
                st["delta"] = 1.0 + b - a
                st["k1"] = st["delta"] * F(0.0416667, a, 0.0138889) / F(b, st["beta"], -0.777778)
                st["k2"] = F(0.5 + 0.25 / st["delta"], a, 0.25)
            beta, k1, k2 = st["beta"], st["k1"], st["k2"]
            while True:
                u1 = self._unif()
                u2 = self._unif()
                if u1 < 0.5:
                    y = u1 * u2
                    z = u1 * y
                    if F(0.25, u2, z) - y >= k1:
                        continue
                else:
                    z = u1 * u1 * u2
                    if z <= 0.25:
                        v, w = self._vw(u1, beta, b)
                        break
                    if z >= k2:
                        continue
                v, w = self._vw(u1, beta, b)
                if F(alpha, math.log(alpha / (a + w)) + v, -1.3862944) >= math.log(z):
                    break
            return a / (a + w) if aa == a else w / (a + w)

        if not qsame:                                  # algorithm BB
            st["beta"] = math.sqrt((alpha - 2.0) / F(2.0 * a, b, -alpha))
            st["gamma"] = a + 1.0 / st["beta"]
        beta, gamma = st["beta"], st["gamma"]
        while True:
            u1 = self._unif()
            u2 = self._unif()
            v, w = self._vw(u1, beta, a)
            z = u1 * u1 * u2
            r = F(gamma, v, -1.3862944)
            s = a + r - w
            if s + 2.609438 >= 5.0 * z:
                break
            t = math.log(z)
            if s > t:
                break
            if not F(alpha, math.log(alpha / (b + w)), r) < t:
                break
        return b / (b + w) if aa != a else w / (b + w)

    # ---- R-level functions ----

    def rdunif(self, n, b, a=1, before_r36=False):
        """purrr::rdunif(n, b, a = 1): sample(b1 - a1 + 1, n, replace = TRUE) + a1 - 1 with a1 = min(a, b),
        b1 = max(a, b). Whole numbers as int64 when a and b are whole, as float64 otherwise."""
        a1, b1 = min(a, b), max(a, b)
        out = self.sample_int(b1 - a1 + 1, n, before_r36=before_r36) + a1 - 1
        return out.astype(np.int64) if float(a1).is_integer() and float(b1).is_integer() else out.astype(np.float64)

    def rnorm(self, n, mean=0.0, sd=1.0):
        """rnorm(n, mean, sd) with normal.kind = "Inversion". mean and sd are recycled as in R; sd = 0 draws
        nothing and returns mean."""
        n = int(n)
        out = np.empty(n)
        for i, (mu, sigma) in enumerate(zip(_recycle(mean, n), _recycle(sd, n))):
            if math.isnan(mu) or not math.isfinite(sigma) or sigma < 0.0:
                out[i] = math.nan
            elif sigma == 0.0 or not math.isfinite(mu):
                out[i] = mu
            else:
                out[i] = self._F(sigma, self._norm_rand(), mu)
        return out

    def rgamma(self, n, shape, scale=1.0, rate=None):
        """rgamma(n, shape, rate, scale = 1/rate): shape and scale are recycled as in R."""
        n = int(n)
        if rate is not None:
            scale = 1.0 / np.asarray(rate, dtype=np.float64)
        return np.array([self._rgamma1(a, s) for a, s in zip(_recycle(shape, n), _recycle(scale, n))],
                        dtype=np.float64).reshape(n)

    def rbeta(self, n, shape1, shape2):
        """rbeta(n, shape1, shape2), central beta: shapes are recycled as in R."""
        n = int(n)
        return np.array([self._rbeta1(a, b) for a, b in zip(_recycle(shape1, n), _recycle(shape2, n))],
                        dtype=np.float64).reshape(n)

    def sample_prob(self, x_len, size, prob, before_r36=False):
        """sample.int(x_len, size, replace = TRUE, prob = prob): positions 1..x_len. For sample(x, size, TRUE, prob)
        use x[sample_prob(len(x), size, prob) - 1] (but note R's sample(x) with a single number x >= 1 samples
        1:x). R uses Walker's alias method when more than 200 of x_len * p > 0.1; only that method depends on
        before_r36. Sampling without replacement is not covered."""
        n, size = int(x_len), int(size)
        p = [float(v) for v in prob]
        if len(p) != n:
            raise ValueError("incorrect number of probabilities")
        total, npos = 0.0, 0
        for v in p:
            if not math.isfinite(v):
                raise ValueError("NA in probability vector")
            if v < 0.0:
                raise ValueError("negative probability")
            if v > 0.0:
                npos += 1
                total += v
        if npos == 0:
            raise ValueError("too few positive probabilities")
        p = [v / total for v in p]
        out = np.empty(size, dtype=np.int64)
        if sum(1 for v in p if n * v > 0.1) > 200:
            self._walker(n, p, size, before_r36, out)
            return out
        perm = list(range(1, n + 1))
        _revsort(p, perm)
        for i in range(1, n):
            p[i] += p[i - 1]
        for i in range(size):
            rU = self._unif()
            j = 0
            while j < n - 1 and not rU <= p[j]:
                j += 1
            out[i] = perm[j]
        return out

    def _walker(self, n, p, size, before_r36, out):
        """walker_ProbSampleReplace in src/main/random.c (alias method, Ripley 1987 Alg 3.13B)."""
        HL = [0] * n
        alias = [0] * n
        q = [v * n for v in p]
        H, L = 0, n
        for i in range(n):
            if q[i] < 1.0:
                HL[H] = i
                H += 1
            else:
                L -= 1
                HL[L] = i
        if H > 0 and L < n:
            for k in range(n - 1):
                i = HL[k]
                j = HL[L]
                alias[i] = j
                q[j] += q[i] - 1.0
                if q[j] < 1.0:
                    L += 1
                if L >= n:
                    break
        for i in range(n):
            q[i] += i
        for i in range(size):
            if before_r36:
                rU = self._unif() * n
                k = int(rU)
            else:
                k = int(self._unif_index(n, False))
                rU = k + self._unif()
            out[i] = k + 1 if rU < q[k] else alias[k] + 1


if __name__ == "__main__":        # a library: imported by an engine or a check; run directly it only says what it is
    print(__doc__)
