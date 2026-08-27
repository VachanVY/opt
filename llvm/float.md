<details>

# Floating Point Notes (First Principles → LLVM)

## 1. Why Do We Need Floating Point?

Integers can only represent whole numbers.

Examples:

```
5
42
-100
```

But they cannot exactly represent:

```
5.25
0.001
123456.789
```

We need a way to represent numbers with fractions.

---

# 2. Scientific Notation

Instead of writing

```
123000
```

we write

```
1.23 × 10^5
```

Instead of

```
0.00045
```

we write

```
4.5 × 10^-4
```

A floating-point number stores

```
Sign
Significand (Mantissa)
Exponent
```

Computers do exactly the same thing, except they use base 2 instead of base 10.

```
1.01011 × 2^17
```

The binary point "floats" because the exponent determines where it lies.

---

# 3. Binary Fractions

Binary fractions work exactly like decimal fractions.

```
101.101₂
```

means

```
1×2²
+0×2¹
+1×2⁰
+1×2⁻¹
+0×2⁻²
+1×2⁻³
```

which equals

```
4 + 1 + 0.5 + 0.125 = 5.625
```

---

# 4. Not Every Decimal Can Be Represented

Some numbers have exact binary representations.

```
0.5 = 0.1₂

0.25 = 0.01₂

0.75 = 0.11₂
```

But

```
0.1
```

becomes

```
0.000110011001100110...
```

It repeats forever.

Since computers have limited bits, they must cut it off.

This introduces **rounding error**.

That is why

```cpp
0.1 + 0.2
```

often becomes

```
0.30000000000000004
```

---

# 5. IEEE 754

IEEE 754 is the international standard that defines floating-point arithmetic.

It specifies:

* How floats are stored
* How arithmetic is performed
* How rounding works
* Infinity
* NaN
* Subnormal numbers
* Floating-point exceptions

Without IEEE 754, different CPUs could produce different answers for the same program.

---

# 6. Float Layout

A 32-bit float is

```
--------------------------------
| Sign | Exponent | Fraction   |
--------------------------------
   1        8          23
```

### Sign

```
0 = positive

1 = negative
```

### Exponent

Stores the power of two.

### Fraction

Stores the significand without its leading 1.

---

# 7. Normalization

Instead of storing

```
10101₂
```

we normalize it.

```
1.0101 × 2⁴
```

Every normalized binary number starts with

```
1.
```

Therefore IEEE doesn't store this leading 1.

It is called the **implicit leading bit**.

---

# 8. Exponent Bias

Exponents can be negative.

Instead of storing

```
-5
```

IEEE stores

```
-5 + bias
```

For float,

```
bias = 127
```

Example

```
Actual exponent = 3

Stored exponent = 130
```

When reading

```
Actual exponent = stored − 127
```

---

# 9. Precision vs Range

Integers

```
Exact
Limited range
```

Floating point

```
Huge range

Limited precision
```

Large floating-point numbers become farther apart.

Not every integer is representable once numbers become large enough.

---

# 10. Why Floating Point Isn't Associative

Integers satisfy

```
(a+b)+c

=

a+(b+c)
```

Floating point does not.

Example

```
a = 1e30

b = -1e30

c = 1
```

```
(a+b)+c = 1

a+(b+c) = 0
```

The small value is rounded away.

Because of this, compilers cannot freely reorder floating-point operations.

---

# 11. Special Values

IEEE defines

## +Infinity

```
1 / 0
```

## -Infinity

```
-1 / 0
```

## NaN

```
0 / 0

sqrt(-1)
```

NaN has unusual behavior.

```
NaN == NaN

false
```

---

# 12. Normal Numbers

Normal floating-point numbers always have the form

```
1.fraction × 2^exponent
```

The leading 1 is implicit.

---

# 13. Why Subnormal (Denormal) Numbers Exist

Suppose we have a toy floating-point format.

The smallest exponent available is

```
-2
```

We repeatedly divide by two.

```
1.000 × 2²

↓

1.000 × 2¹

↓

1.000 × 2⁰

↓

1.000 × 2⁻¹

↓

1.000 × 2⁻²
```

Now divide again.

Mathematically we get

```
1.000 × 2⁻³
```

But our exponent field cannot represent −3 because all exponent values have already been used.

Without any special handling, the next representable value would simply be

```
0
```

creating a huge gap.

---

# 14. IEEE's Clever Solution

Instead of decreasing the exponent further,

IEEE fixes the exponent at its smallest value and removes the implicit leading 1.

Instead of

```
1.000 × 2⁻³
```

we store

```
0.100 × 2⁻²
```

These are mathematically identical.

```
1 × 2⁻³

=

0.5 × 2⁻²

=

1/8
```

Now we can continue

```
0.100 × 2⁻²

↓

0.010 × 2⁻²

↓

0.001 × 2⁻²

↓

0
```

The exponent remains fixed while the significand shrinks.

This allows numbers to gradually approach zero.

This is called **gradual underflow**.

---

# 15. How the CPU Detects Subnormal Numbers

A float has

```
Sign
Exponent
Fraction
```

The CPU first examines the exponent.

### Normal

```
Exponent ≠ 0

Exponent ≠ all ones
```

Interpret as

```
1.fraction × 2^(exponent-bias)
```

---

### Zero

```
Exponent = 0

Fraction = 0
```

Represents

```
+0

or

-0
```

---

### Subnormal

```
Exponent = 0

Fraction ≠ 0
```

Interpret as

```
0.fraction × 2^(1-bias)
```

Notice the leading 1 is no longer assumed.

---

### Infinity / NaN

```
Exponent = all ones
```

Then the fraction determines whether the value is

```
Infinity

or

NaN
```

---

# 16. Why CPUs Don't Like Subnormals

Normal numbers always begin with

```
1.
```

Hardware is optimized for that assumption.

Subnormals begin with

```
0.
```

Special logic is needed.

Historically many processors execute subnormal arithmetic much more slowly.

---

# 17. FTZ and DAZ

To improve performance, processors often support two modes.

## FTZ (Flush To Zero)

If a result is subnormal,

```
return 0
```

instead.

---

## DAZ (Denormals Are Zero)

If an input is subnormal,

treat it as zero before computation.

---

These sacrifice numerical accuracy for performance.

---

# 18. Why LLVM Cares

LLVM must define the meaning of floating-point operations.

It mostly follows IEEE 754.

However, real hardware differs from IEEE in several ways.

Examples:

* FTZ
* DAZ
* x87 extended precision
* Hidden floating-point environment
* Different math libraries
* Fast-math optimizations

LLVM must define precise semantics so optimizations remain correct.

---

# 19. Biggest Takeaways

1. Floating-point numbers are scientific notation in base 2.

2. They trade precision for enormous range.

3. Not every decimal can be represented exactly.

4. Rounding happens constantly.

5. Floating-point arithmetic is not associative.

6. Subnormal numbers prevent a sudden jump from the smallest normal number to zero.

7. IEEE 754 is the rulebook that defines almost all floating-point behavior.

8. LLVM spends enormous effort preserving or intentionally relaxing IEEE semantics depending on optimization settings.

</details>