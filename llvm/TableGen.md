## TableGen — TL;DR

* **TableGen = declarative language used at LLVM build time.**
* `.td` files describe target information → `llvm-tblgen` generates `.inc` C++/tables.
* Runtime LLVM does **not interpret `.td` files**.

### Core syntax

```tablegen
def R0 : Register<"r0", 0>;
```

* `def` → creates a concrete record.
* `class` → reusable template/base definition.
* `:` → inheritance.
* `<...>` → template arguments.
* `let` → override a field.
* `?` → uninitialized/unknown value.
* `def : ...` → anonymous record.

### Important types

```tablegen
bit        // 0 or 1
int        // integer
string     // text
bits<8>    // 8 individual bits
list<int>  // list
dag        // DAG expression
code       // source-code-like text
```

### DAG syntax

```tablegen
(add GPR:$lhs, GPR:$rhs)
```

Means:

```text
        add
       /   \
     lhs   rhs
```

`$lhs` and `$rhs` are **named DAG operands**.

### Instruction definition

Conceptually:

```tablegen
def ADDrr :
  Instruction<
    (outs GPR:$dst),
    (ins GPR:$lhs, GPR:$rhs),
    "add $lhs, $rhs",
    [(set GPR:$dst,
          (add GPR:$lhs, GPR:$rhs))]
  >;
```

* `(outs ...)` → outputs
* `(ins ...)` → inputs
* `"add ..."` → assembly syntax
* `(set ...)` → instruction-selection pattern

### `Pat<>`

```tablegen
def : Pat<
  (add GPR:$lhs, GPR:$rhs),
  (ADDrr GPR:$lhs, GPR:$rhs)
>;
```

Means:

```text
Generic DAG:
    add lhs, rhs

        ↓ match

Target instruction:
    ADDrr lhs, rhs
```

### `multiclass`

Used to generate related instructions:

```tablegen
multiclass ALU<string op> {
  def rr : ...;
  def ri : ...;
}
```

Then:

```tablegen
defm ADD : ALU<"add">;
```

generates multiple records.

### Bang operators

TableGen expressions:

```tablegen
!add(A, B)
!sub(A, B)
!and(A, B)
!or(A, B)
!if(cond, A, B)
!eq(A, B)
!foreach(...)
!cast<...>(...)
```

### Where it fits in LLVM

```text
                 BUILD TIME
.td files
   ↓
llvm-tblgen
   ↓
Generated .inc files
   ↓
Compiled into LLVM
   │
   ▼
              COMPILER RUNTIME
LLVM IR
  ↓
SelectionDAG / GlobalISel
  ↓
legalization / combines
  ↓
instruction selection
  ↓
MachineInstr
  ↓
scheduling
  ↓
register allocation
  ↓
assembly
```

### Most important thing for your LLVM work

Think:

> **TableGen describes what the target looks like; C++ implements the algorithms that operate on it.**

For SelectionDAG specifically:

```text
.td instruction patterns
        ↓
llvm-tblgen -gen-dag-isel
        ↓
generated matcher
        ↓
SelectionDAG instruction selection
        ↓
MachineInstr
```
