# TL;DR for the LVN behavior to match
The tests in lvn are basically saying:

Reuse equivalent computations:
- same op + same args => same value number
e.g. add a b then later add a b should become id or constant, not recomputed
- Canonicalize commutative ops:
add a b and add b a are equivalent
same for mul
- Respect clobbering/reassignment:
if x is overwritten, old value-number facts for x must be invalidated
this is the key in clobber.bril and reassign.bril
- Propagate copies:
if a value is just id somevar, use the original value instead of a new redundant computation
- Fold constants aggressively:
and/or/not with known constants should simplify
e.g. and false x => false, or true x => true
but do not fold when the result depends on non-constant variables
- Keep it local:
only value-number within a block, based on current definitions and reads

The most important practical rules
- Same expression shape => same value number.
- Reassignment kills prior names.
- Commutative ops must be normalized.
- Constant folding should cover logical ops as well as arithmetic/comparisons.
- Replace redundant exprs with id to a canonical variable or with a constant.
