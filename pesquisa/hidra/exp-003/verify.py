"""HIDRA-003: exact finite-dimensional two-round purity audit.

No cryptographic security, hardware or performance claims. Stdlib only.
All integer amplitudes are numerators over sqrt(n).
"""
import itertools
import json
import sys
from collections import Counter

def forward(l, r, f):
    return r, l ^ f[r]

def inverse(a, b, f):
    return b ^ f[a], a

def propel(state, f):
    n = len(f)
    out = [[0j for _ in range(n)] for _ in range(n)]
    for l in range(n):
        for r in range(n):
            a, b = forward(l, r, f)
            out[a][b] = state[l][r]
    return out

def squared_modulus(z):
    # Gaussian-integer components remain exact at this bounded dimension.
    a, b = int(z.real), int(z.imag)
    assert z.real == a and z.imag == b
    return a*a + b*b

def purity_numerator(state):
    # Tr((AA^dagger)^2) with unnormalized amplitude numerator A.
    return sum(squared_modulus(sum(x * y.conjugate() for x, y in zip(row, other)))
               for row in state for other in state)

def exact_binary_purity(rows):
    # Independent combinatorial evaluation for uniform basis-left input.
    return sum(len(a & b) ** 2 for a in rows for b in rows)

def basis_uniform(n):
    return [[int(l == 0) for r in range(n)] for l in range(n)]

def enumerate_chains(m):
    n = 1 << m
    functions = list(itertools.product(range(n), repeat=n))
    state = basis_uniform(n)
    outcomes = Counter()
    pairs = Counter()
    inverse_checks = 0
    for f in functions:
        first = propel(state, f)
        p1 = purity_numerator(first)
        groups = [set(r for r in range(n) if f[r] == a) for a in range(n)]
        assert p1 == sum(len(group) ** 2 for group in groups)
        assert sum(squared_modulus(x) for row in first for x in row) == n
        for g in functions:
            second = propel(first, g)
            p2 = purity_numerator(second)
            shifted = [set(r ^ g[a] for r in group)
                       for a, group in enumerate(groups)]
            assert p2 == exact_binary_purity(shifted)
            assert p1 <= p2 <= n*n
            assert p2 >= n
            assert sum(squared_modulus(x) for row in second for x in row) == n
            # Exhaustive inverse/forward consistency on all computational states.
            for l in range(n):
                for r in range(n):
                    a, b = forward(l, r, f)
                    c, d = forward(a, b, g)
                    assert inverse(*inverse(c, d, g), f) == (l, r)
                    inverse_checks += 1
            k1, k2 = int(p1), int(p2)
            pairs[(k1,k2)] += 1
            outcomes['equal' if p2 == p1 else 'increased_purity'] += 1
            outcomes['product_after_two' if p2 == n*n else 'entangled_after_two'] += 1
            if p1 < n*n and p2 == n*n:
                outcomes['disentangled'] += 1
    assert sum(pairs.values()) == len(functions)**2
    return dict(m=m, dimension=n*n, functions=len(functions),
                ordered_pairs=len(functions)**2, denominator=n*n,
                inverse_basis_checks=inverse_checks,
                outcomes=dict(sorted(outcomes.items())),
                purity_transition_counts=[dict(first_numerator=a, second_numerator=b, chains=c)
                 for (a,b),c in sorted(pairs.items())])

def controls():
    ident = (0,1)
    swap = (0,0)
    l0_rplus = [[1,1],[0,0]]
    lplus_r0 = [[1,0],[1,0]]
    l0_ri = [[1,1j],[0,0]]
    # Raw Gaussian integers; normalization denominator = 2.
    def numerators(state, f, g):
        a = propel(state,f)
        b = propel(a,g)
        assert sum(squared_modulus(x) for row in b for x in row) == 2
        return [purity_numerator(a),purity_numerator(b)]
    out = {
      'two_swaps_identity': numerators(l0_rplus, swap, swap),
      'bell_then_product': numerators(l0_rplus, ident, ident),
      'preserved_bell': numerators(l0_rplus, ident, swap),
      'product_then_bell_different_input': numerators(lplus_r0, ident, ident),
      'complex_phase_bell_then_product': numerators(l0_ri, ident, ident)
    }
    assert propel(propel(l0_rplus,swap),swap) == l0_rplus
    assert out == {'two_swaps_identity':[4,4],'bell_then_product':[2,4],
                   'preserved_bell':[2,2],'product_then_bell_different_input':[4,2],
                   'complex_phase_bell_then_product':[2,4]}
    return out

def main():
    assert not sys.flags.optimize, 'run without -O'
    report = {'schema_version':1,'experiment':'HIDRA-003',
              'input':'left |0>, right uniform, exact integer amplitude numerators',
              'enumerations':[enumerate_chains(m) for m in (1,2)],
              'controls_denominator':4,'controls':controls()}
    print(json.dumps(report, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()

