"""Post-hoc enumeration to distinguish the two fits to task 28 of stream 760."""
from itertools import product
from run import label

edges = list(product(range(4), repeat=2))
errors = 0
for i in range(65536):
    es = {e for j, e in enumerate(edges) if i >> j & 1}
    if label(('dense', 'y', 'v'), es) != label(('dense', 'u', 'v'), es):
        if not errors:
            print('first difference', sorted(es))
        errors += 1
print('different on', errors, 'of 65536')
