# LLVM TableGen — Notes

## 1. What is TableGen?

**TableGen is LLVM's declarative description language and code-generation tool.**

It is used heavily in LLVM backends to describe things such as:

- Instructions
- Registers
- Register classes
- Instruction-selection patterns
- Calling conventions
- Instruction encodings
- Scheduling information
- Pseudo-instructions
- Disassembler/emitter information

The important distinction:

> **TableGen is not a pass that runs while compiling a user's program. It runs at LLVM build time and generates C++/tables that are compiled into LLVM.**

The executable that processes `.td` files is:

```text
llvm-tblgen
```

---

# 2. Where TableGen fits in the LLVM backend pipeline

There are two different timelines.

## LLVM build time

```text
*.td files
    |
    v
llvm-tblgen
    |
    +--> instruction information
    +--> register information
    +--> DAG instruction selector
    +--> encoders
    +--> calling-convention code
    +--> scheduling information
    |
    v
generated .inc / C++ / tables
    |
    v
C++ compilation
    |
    v
llc / clang backend
```

## When compiling a program

```text
C / C++ / IR
    |
    v
LLVM IR
    |
    v
CodeGen
    |
    +--> SelectionDAG / GlobalISel
    +--> DAG combines / legalization
    +--> instruction selection
    +--> scheduling
    +--> register allocation
    +--> machine optimization
    +--> assembly emission
    |
    v
assembly / object code
```

**TableGen does not run in this second pipeline.**

Instead, the compiler is using code/tables that TableGen generated earlier.

---

# 3. The most important mental model

Think of TableGen as:

> **A declarative database of target information + generators that turn that information into compiler code/tables.**

For example:

```tablegen
def R0 {
  string Name = "r0";
  int Number = 0;
}
```

conceptually describes:

```text
Record: R0

Name   = "r0"
Number = 0
```

The TableGen backend decides what that information means.

This is important:

> TableGen itself does not inherently know that `R0` is a CPU register or that `Opcode` means an instruction opcode.

Those meanings come from the classes/records and the particular TableGen backend consuming them.

---

# 4. `.td` files

TableGen source files normally use the `.td` extension.

A target may contain files such as:

```text
ZSP.td
ZSPInstrInfo.td
ZSPRegisterInfo.td
ZSPCallingConv.td
```

Files can include other TableGen files:

```tablegen
include "ZSPInstrInfo.td"
include "ZSPRegisterInfo.td"
```

This is roughly like textual inclusion: the included file becomes part of the input being parsed.

---

# 5. Comments

Single-line:

```tablegen
// comment
```

Multi-line:

```tablegen
/*
  comment
  comment
*/
```

---

# 6. `def` — concrete record

The most fundamental construct is:

```tablegen
def R0;
```

This creates a concrete TableGen record named `R0`.

You can also give it fields:

```tablegen
def R0 {
  string Name = "r0";
  int Number = 0;
  bit Reserved = 0;
}
```

Conceptually:

```text
R0
├── Name     = "r0"
├── Number   = 0
└── Reserved = 0
```

A `def` is a **concrete record**.

---

# 7. Fields

Fields store values in records/classes.

Example:

```tablegen
def R0 {
  string Name = "r0";
  int Number = 0;
  bit Reserved = 0;
}
```

Fields:

```text
Name
Number
Reserved
```

Types:

```text
string
int
bit
```

---

# 8. Important TableGen types

## `bit`

Boolean-like value:

```tablegen
bit IsLoad = 1;
bit IsStore = 0;
```

Values are `0` or `1`.

---

## `int`

Integer:

```tablegen
int Opcode = 42;
int Offset = -4;
```

---

## `string`

String:

```tablegen
string Name = "ADD";
```

---

## `bits<N>`

A fixed-size collection of bits.

```tablegen
bits<8> Opcode = 0b10110011;
```

Useful for instruction encodings.

You may see things like:

```tablegen
let Inst{7-4} = Opcode;
```

meaning:

```text
Put Opcode into instruction bits 7 through 4.
```

---

## `list<T>`

A list whose elements have type `T`.

```tablegen
list<int> Values = [1, 2, 3, 4];
```

or:

```tablegen
list<Register> Registers = [R0, R1, R2];
```

---

## `dag`

A DAG value.

Example:

```tablegen
(add GPR:$lhs, GPR:$rhs)
```

Conceptually:

```text
       add
      /   \
    lhs   rhs
```

This is extremely important for SelectionDAG instruction-selection patterns.

**Important:**

```text
TableGen DAG
    !=
SelectionDAG C++ object
```

A TableGen DAG is a declarative description/pattern that can be used to generate instruction-selection machinery.

---

## `code`

Used for code fragments:

```tablegen
code Foo = [{
  return something;
}];
```

---

# 9. `?` — unknown/uninitialized value

You will see:

```tablegen
int Opcode = ?;
```

This means:

> The value is intentionally not specified yet.

This is useful when a parent class defines a field that subclasses are expected to fill in.

Example:

```tablegen
class Instruction {
  int Opcode = ?;
}

def ADD : Instruction {
  let Opcode = 42;
}
```

---

# 10. `class` — reusable definition/template

A TableGen `class` defines reusable structure.

Example:

```tablegen
class Register<string name, int number> {
  string Name = name;
  int Number = number;
}
```

Then:

```tablegen
def R0 : Register<"r0", 0>;
def R1 : Register<"r1", 1>;
def R2 : Register<"r2", 2>;
```

Conceptually:

```text
Register
   |
   +-- R0
   +-- R1
   +-- R2
```

A TableGen class is best thought of as:

> **A reusable bundle of fields and parameters.**

Do not think of it as exactly equivalent to a C++ class.

---

# 11. `:` — inheritance

This:

```tablegen
def R0 : Register<"r0", 0>;
```

means:

```text
R0 inherits from Register
```

The parent class provides fields/structure that become part of `R0`.

For example:

```tablegen
class Instruction {
  int Opcode = ?;
  bit IsBranch = 0;
}

def ADD : Instruction {
  let Opcode = 42;
}
```

Conceptually:

```text
ADD
├── Opcode   = 42
└── IsBranch = 0
```

---

# 12. Multiple inheritance

TableGen can have multiple parent classes:

```tablegen
def ADD : Instruction, Commutable, ALU;
```

Conceptually:

```text
             Instruction
                  |
Commutable -----> ADD <----- ALU
```

The resulting record receives the fields/properties supplied by those classes.

---

# 13. Template parameters

A class can take parameters:

```tablegen
class Instruction<int opcode> {
  int Opcode = opcode;
}
```

Then:

```tablegen
def ADD : Instruction<42>;
```

The mapping is:

```text
opcode = 42
```

and therefore:

```text
Opcode = 42
```

Important distinction:

```text
opcode
```

is a **template parameter**.

```text
Opcode
```

is a **field**.

---

# 14. `let` — override a field

Suppose:

```tablegen
class Instruction {
  int Opcode = ?;
  bit IsCommutable = 0;
}
```

Then:

```tablegen
def ADD : Instruction {
  let Opcode = 42;
  let IsCommutable = 1;
}
```

`let` means:

> Override/change the value of an existing field.

This is extremely common in LLVM `.td` files.

---

# 15. `let ... in {}` — scoped override

You can apply a value to everything in a block:

```tablegen
let IsCommutable = 1 in {
  def ADD : ...;
  def SUB : ...;
  def MUL : ...;
}
```

Conceptually:

```text
ADD -> IsCommutable = 1
SUB -> IsCommutable = 1
MUL -> IsCommutable = 1
```

This avoids repeating:

```tablegen
let IsCommutable = 1;
```

inside every definition.

---

# 16. Anonymous records

This:

```tablegen
def : Pat<...>;
```

has no explicit record name.

It means:

> Create this record, but don't give it a name because nothing needs to refer to it directly.

This is extremely common for instruction patterns.

---

# 17. `multiclass`

A `multiclass` is a reusable template that can create **multiple records**.

Example:

```tablegen
multiclass ADD {
  def rr : Instruction;
  def ri : Instruction;
}
```

This describes a family:

```text
ADD
├── rr
└── ri
```

Then:

```tablegen
defm ADD : ADD;
```

instantiates the multiclass.

Think:

```text
class
  -> reusable template for one record

multiclass
  -> reusable template for multiple records
```

---

# 18. `defm`

`defm` instantiates a multiclass.

Example:

```tablegen
multiclass Foo {
  def A : Instruction;
  def B : Instruction;
}

defm X : Foo;
```

The multiclass generates the records it defines.

You will see `multiclass` + `defm` frequently in real LLVM instruction descriptions.

---

# 19. `defvar`

`defvar` creates a TableGen variable.

Example:

```tablegen
defvar X = 10;
```

Then:

```tablegen
def Foo {
  int Value = X;
}
```

Think of it as a temporary/local TableGen value, not a record.

---

# 20. `foreach`

TableGen supports iteration.

Conceptually:

```tablegen
foreach i = 0...3 in {
  ...
}
```

can be used to generate repetitive definitions.

This is useful for architectures with many similarly structured registers or instructions.

---

# 21. Bang operators: `!`

TableGen has built-in operators/functions beginning with `!`.

Examples:

```tablegen
!add(A, B)
!sub(A, B)
!mul(A, B)

!eq(A, B)
!ne(A, B)

!and(A, B)
!or(A, B)
!xor(A, B)

!if(Condition, A, B)

!strconcat("ADD", "rr")
```

Think:

```text
!add(...)
```

as:

> TableGen's built-in function for performing addition.

---

# 22. Arithmetic

Examples:

```tablegen
!add(1, 2)
```

produces:

```text
3
```

```tablegen
!sub(10, 3)
```

produces:

```text
7
```

```tablegen
!mul(4, 5)
```

produces:

```text
20
```

---

# 23. Comparisons

Examples:

```tablegen
!eq(A, B)
!ne(A, B)
!lt(A, B)
!le(A, B)
!gt(A, B)
!ge(A, B)
```

These produce boolean-like values.

---

# 24. Bitwise/logical operations

Examples:

```tablegen
!and(A, B)
!or(A, B)
!xor(A, B)
!not(A)
```

Shifts:

```tablegen
!shl(A, B)
!srl(A, B)
!sra(A, B)
```

---

# 25. `!if`

This is very common:

```tablegen
!if(Condition, TrueValue, FalseValue)
```

Example:

```tablegen
!if(Is64Bit, 8, 4)
```

means:

```text
if Is64Bit:
    8
else:
    4
```

It is an **expression**, not necessarily a normal control-flow block.

---

# 26. String operations

Example:

```tablegen
!strconcat("ADD", "rr")
```

produces:

```text
"ADDrr"
```

These are useful when generating instruction/register names.

---

# 27. List operations

Examples include:

```tablegen
!listconcat(A, B)
!head(List)
!tail(List)
!size(List)
!empty(List)
```

These are useful for generating large sets of records.

---

# 28. `!foreach`

There is also an expression form:

```tablegen
!foreach(x, List, ExpressionUsingX)
```

Conceptually:

```text
for each x in List:
    evaluate ExpressionUsingX
```

It produces a list of the results.

---

# 29. `#` — name concatenation

You may see:

```tablegen
def R#i : Register<...>;
```

If:

```text
i = 3
```

this can produce a name such as:

```text
R3
```

This is useful when generating repetitive record names.

---

# 30. `include`

```tablegen
include "SomeFile.td"
```

includes another TableGen source file.

LLVM targets therefore have a hierarchy of `.td` files.

For example:

```text
ZSP.td
 |
 +-- ZSPInstrInfo.td
 |
 +-- ZSPRegisterInfo.td
 |
 +-- ZSPCallingConv.td
```

---

# 31. `assert`

TableGen can validate assumptions:

```tablegen
assert Condition, "error message";
```

If the condition is false, TableGen reports an error.

Useful for catching invalid target descriptions at build time.

---

# 32. `dump`

You can dump a TableGen value/record while debugging a `.td` file.

Conceptually:

```tablegen
dump Foo;
```

This is useful when trying to understand what inheritance and expressions produced.

---

# 33. `dag` syntax in detail

This is particularly important for LLVM backends.

A DAG:

```tablegen
(add GPR:$lhs, GPR:$rhs)
```

contains:

```text
operator:
    add

arguments:
    GPR:$lhs
    GPR:$rhs
```

Graphically:

```text
          add
         /   \
      lhs     rhs
```

The `$` names the operands.

---

# 34. `$name` — DAG operand names

Example:

```tablegen
GPR:$lhs
```

has two pieces:

```text
GPR
 |
 +-- operand/register-class/type information

$lhs
 |
 +-- operand name
```

Therefore:

```tablegen
(add GPR:$lhs, GPR:$rhs)
```

means approximately:

```text
an add operation

with operand named lhs
and operand named rhs
```

---

# 35. `outs` and `ins`

You will frequently see:

```tablegen
(outs GPR:$dst)
```

and:

```tablegen
(ins GPR:$lhs, GPR:$rhs)
```

These are DAG expressions.

Conceptually:

```text
(outs GPR:$dst)

    outs
      |
     dst
```

and:

```text
(ins GPR:$lhs, GPR:$rhs)

        ins
       /   \
     lhs   rhs
```

`outs` and `ins` are generally records/classes defined by LLVM's target-description infrastructure, rather than primitive TableGen keywords.

---

# 36. Register classes

You will see definitions such as:

```tablegen
def GPR : RegisterClass<
  "ZSP",
  [i32],
  32,
  (add R0, R1, R2, R3)
>;
```

Conceptually:

```text
GPR
├── target = ZSP
├── usable for = i32
├── register width = 32
└── registers = R0, R1, R2, R3
```

A register class describes a group of registers that can be used for particular machine operands/value types.

---

# 37. Instruction definitions

A real instruction often looks conceptually like:

```tablegen
def ADDrr :
    ALUInst<
      (outs GPR:$dst),
      (ins GPR:$lhs, GPR:$rhs),
      "add $lhs, $rhs",
      [(set GPR:$dst,
            (add GPR:$lhs, GPR:$rhs))]
    >;
```

Do **not** try to understand this all at once.

Break it down.

```text
def ADDrr
    |
    +-- inherits from ALUInst
             |
             +-- outputs
             |
             +-- inputs
             |
             +-- assembly syntax
             |
             +-- SelectionDAG pattern
```

---

# 38. `(outs ...)`

```tablegen
(outs GPR:$dst)
```

says that the instruction has an output operand named `dst`, belonging to the appropriate register class/type.

---

# 39. `(ins ...)`

```tablegen
(ins GPR:$lhs, GPR:$rhs)
```

says the instruction has input operands:

```text
lhs
rhs
```

---

# 40. Assembly string

You may see:

```tablegen
"add $lhs, $rhs"
```

This describes the assembly syntax/template used when printing the instruction.

The `$lhs` and `$rhs` refer to named operands.

---

# 41. SelectionDAG instruction patterns

The most important part for SelectionDAG is something like:

```tablegen
[(set GPR:$dst,
      (add GPR:$lhs, GPR:$rhs))]
```

Read this as:

```text
If the DAG represents:

       add
      /   \
    lhs   rhs

then this target instruction can implement it,
producing dst.
```

Conceptually:

```text
SelectionDAG pattern:

        add
       /   \
     lhs   rhs

             |
             v

Target instruction:

        ADDrr
       /     \
     lhs     rhs
```

This is one of the major bridges between LLVM's target-independent operations and target-specific machine instructions.

---

# 42. `set`

Consider:

```tablegen
(set GPR:$dst,
     (add GPR:$lhs, GPR:$rhs))
```

Conceptually:

```text
             set
            /   \
          dst    add
                /   \
              lhs   rhs
```

Equivalent mental model:

```text
dst = lhs + rhs
```

in the DAG pattern language.

---

# 43. `Pat`

Another extremely important construct:

```tablegen
def : Pat<
  (add GPR:$lhs, GPR:$rhs),
  (ADDrr GPR:$lhs, GPR:$rhs)
>;
```

Read it as:

```text
MATCH:

    add lhs, rhs

SELECT:

    ADDrr lhs, rhs
```

So:

```text
generic DAG
    |
    | pattern match
    v
target instruction
```

This is consumed by the relevant TableGen instruction-selector generator.

---

# 44. `Pat` vs actual SelectionDAG

This distinction is extremely important:

```text
TableGen:

(add GPR:$lhs, GPR:$rhs)

        |
        v

declarative instruction-selection pattern
```

is not the same object as:

```text
SelectionDAG C++:

SDNode *
```

during compilation.

The TableGen pattern is a **description used to generate matching machinery**.

The SelectionDAG is the **actual runtime compiler data structure**.

---

# 45. TableGen backends

The `.td` files are consumed by different TableGen generators.

Examples:

```text
-gen-instr-info
-gen-register-info
-gen-dag-isel
-gen-global-isel
-gen-emitter
-gen-callingconv
-gen-pseudo-lowering
-gen-disassembler
```

Conceptually:

```text
              *.td
                |
                v
           llvm-tblgen
                |
       +--------+--------+---------+
       |        |        |         |
       v        v        v         v
   InstrInfo  RegInfo  DAGISel   Emitter
       |        |        |         |
       v        v        v         v
     .inc     .inc     .inc      .inc
```

---

# 46. `-gen-instr-info`

Generates instruction information.

The generated information can describe things such as:

```text
opcode
operands
implicit uses
implicit definitions
instruction properties
etc.
```

This feeds LLVM's machine-instruction infrastructure.

---

# 47. `-gen-register-info`

Generates information about:

```text
registers
register numbers
register classes
aliases
subregisters
reserved registers
etc.
```

This information is used throughout backend code generation.

---

# 48. `-gen-dag-isel`

This one is especially important for SelectionDAG.

It reads instruction-selection patterns from `.td` files and generates portions of the DAG instruction selector.

Conceptually:

```text
ZSP instruction patterns
        |
        v
llvm-tblgen -gen-dag-isel
        |
        v
generated DAG matcher
        |
        v
SelectionDAG instruction selection
```

So TableGen does not itself perform instruction selection while compiling a program.

It generates code that performs/participates in instruction selection.

---

# 49. `-gen-emitter`

Generates machine-code emission information.

Conceptually:

```text
MachineInstr
    |
    v
generated CodeEmitter
    |
    v
machine-code bits
```

This is where instruction encoding descriptions become useful.

---

# 50. `-gen-callingconv`

Generates calling-convention logic from TableGen descriptions.

For example, the target can describe rules such as:

```text
argument 1 -> R0
argument 2 -> R1
argument 3 -> stack
return value -> R0
```

The generated information is used by backend calling-convention machinery.

---

# 51. Scheduling information

TableGen is also used to describe processor scheduling information.

Conceptually:

```text
ADD
    latency = 1
    resource = ALU

MUL
    latency = 3
    resource = MUL
```

The resulting generated tables are used by LLVM's scheduling machinery.

For complex targets, this can describe:

- Latency
- Throughput
- Processor resources
- Pipeline stages
- Instruction itineraries
- Packetization constraints

---

# 52. Why `.inc` files appear

During the LLVM build, TableGen can generate files such as:

```text
ZSPGenInstrInfo.inc
ZSPGenRegisterInfo.inc
ZSPGenDAGISel.inc
ZSPGenMCCodeEmitter.inc
```

These are generally not handwritten.

LLVM C++ files include them.

For example, conceptually:

```cpp
#include "ZSPGenDAGISel.inc"
```

Therefore:

```text
handwritten C++
       +
generated TableGen C++
       |
       v
LLVM backend binary
```

---

# 53. How this connects to your SelectionDAG work

Suppose your LLVM IR contains:

```llvm
%3 = add i32 %1, %2
```

Eventually the backend may build a SelectionDAG:

```text
        add:i32
       /       \
     %1         %2
```

Your DAG optimization code may transform this graph:

```text
SelectionDAG construction
        |
        v
DAG Combine
        |
        v
Legalization
        |
        v
Instruction Selection
        |
        v
MachineInstr
```

The instruction selector needs to know:

```text
Which target instruction implements this DAG?
```

That knowledge can come from TableGen patterns such as:

```tablegen
def : Pat<
  (add GPR:$lhs, GPR:$rhs),
  (ADDrr GPR:$lhs, GPR:$rhs)
>;
```

TableGen turns the declarative pattern into instruction-selection machinery.

---

# 54. Example of the complete flow

Suppose you describe:

```tablegen
def : Pat<
  (add GPR:$lhs, GPR:$rhs),
  (ADDrr GPR:$lhs, GPR:$rhs)
>;
```

### Build time

```text
Pattern in .td
     |
     v
llvm-tblgen -gen-dag-isel
     |
     v
generated matcher
     |
     v
compiled into llc
```

### Compile time

```text
LLVM IR

  %3 = add i32 %1, %2

          |
          v

SelectionDAG

       add
      /   \
    %1     %2

          |
          v

generated DAG selector

          |
          v

ADDrr %1, %2

          |
          v

MachineInstr
```

---

# 55. TableGen vs handwritten C++

A useful rule:

## TableGen is good at describing:

```text
What instructions exist?
What registers exist?
What operands do instructions have?
What instruction implements a DAG pattern?
How is an instruction encoded?
What are its properties?
What are scheduling properties?
What are calling-convention rules?
```

## C++ is used for:

```text
Algorithms
Complex target-specific logic
Custom lowering
Custom instruction selection
Custom DAG manipulation
Target-specific optimization
Special cases
```

So a backend usually contains both:

```text
*.td
```

and:

```text
*.cpp
```

They complement each other.

---

# 56. How to read a real `.td` instruction

When you encounter something like:

```tablegen
def ADDrr :
    ALUInst<
      (outs GPR:$dst),
      (ins GPR:$lhs, GPR:$rhs),
      "add $lhs, $rhs",
      [(set GPR:$dst,
            (add GPR:$lhs, GPR:$rhs))]
    >;
```

Use this process.

### Step 1 — Find the parent

Find:

```text
ALUInst
```

Then find its definition:

```tablegen
class ALUInst ...
```

---

### Step 2 — Follow inheritance

Find what `ALUInst` inherits from.

You may eventually get:

```text
ADDrr
  |
  v
ALUInst
  |
  v
Instruction
```

The fields of all those classes contribute to `ADDrr`.

---

### Step 3 — Understand operands

Look at:

```tablegen
(outs GPR:$dst)
(ins GPR:$lhs, GPR:$rhs)
```

---

### Step 4 — Understand assembly syntax

Look at:

```tablegen
"add $lhs, $rhs"
```

---

### Step 5 — Understand the DAG pattern

Look at:

```tablegen
(set GPR:$dst,
     (add GPR:$lhs, GPR:$rhs))
```

---

### Step 6 — Find the generated backend

For SelectionDAG, investigate:

```text
-gen-dag-isel
```

Then find the generated `.inc` file and where it is included.

---

# 57. The syntax you should memorize

For LLVM backend work, these are the most important constructs:

```tablegen
// Concrete record
def Foo;

// Class
class Foo {
  int X = 0;
}

// Parameterized class
class Foo<int X> {
  int Value = X;
}

// Inheritance
def Bar : Foo<42>;

// Override
def Bar : Foo<42> {
  let Value = 100;
}

// Anonymous record
def : Foo<42>;

// Lists
list<int> X = [1, 2, 3];

// Bits
bits<32> Encoding;

// DAG
(add GPR:$lhs, GPR:$rhs)

// Pattern
def : Pat<
  (add GPR:$lhs, GPR:$rhs),
  (ADDrr GPR:$lhs, GPR:$rhs)
>;

// Multiclass
multiclass Foo {
  def A : ...;
  def B : ...;
}

// Instantiate multiclass
defm X : Foo;

// TableGen expression
!add(A, B)

// Conditional expression
!if(Condition, A, B)

// Unknown value
int X = ?;

// Include
include "Other.td"
```

---

# 58. The core mental model

Keep this picture in your head:

```text
                         TableGen language
                                |
              +-----------------+-----------------+
              |                 |                 |
             def              class          multiclass
              |                 |                 |
              +--------- inheritance ------------+
                                |
                                v
                             Records
                                |
              +-----------------+----------------+
              |                 |                |
            fields            lists             DAGs
                                                 |
                                                 v
                                      instruction patterns
                                                 |
                                                 v
                                            llvm-tblgen
                                                 |
                  +------------------------------+-------------------+
                  |              |               |                  |
                  v              v               v                  v
             InstrInfo       RegInfo          DAGISel            Emitter
                  |              |               |                  |
                  +--------------+---------------+------------------+
                                         |
                                         v
                                  generated C++/tables
                                         |
                                         v
                                      LLVM / llc
```

---

# 59. The most important distinction to remember

There are two things that sound similar:

```text
TableGen instruction-selection pattern
```

and:

```text
SelectionDAG
```

They are **not the same thing**.

### TableGen

```text
.td
 |
 v
declarative pattern
 |
 v
generated selector code
```

### SelectionDAG

```text
LLVM IR
 |
 v
runtime DAG
 |
 v
DAG Combine
 |
 v
Legalization
 |
 v
Instruction Selection
```

They meet here:

```text
                 TableGen
                    |
                    | generates
                    v
             DAG selector
                    |
                    |
SelectionDAG ------>+------> MachineInstr
```

---

# 60. Practical learning path for backend development

Do not try to memorize every TableGen feature.

Learn these in order:

```text
1. def
2. class
3. inheritance (:)
4. template parameters <...>
5. let
6. ?
7. defm / multiclass
8. list<T>
9. bits<N>
10. dag
11. $operand names
12. (outs ...)
13. (ins ...)
14. Pat<>
15. ! operators
16. RegisterClass
17. Instruction definitions
18. -gen-dag-isel
19. generated .inc files
```

For SelectionDAG work, **steps 10–18 are the most important**.

---

# 61. One final example tying everything together

Suppose we want a simple target instruction:

```tablegen
class ALUInst<dag outs, dag ins> {
  dag Outputs = outs;
  dag Inputs = ins;
}

def ADDrr :
    ALUInst<
      (outs GPR:$dst),
      (ins GPR:$lhs, GPR:$rhs)
    > {
  let Opcode = 1;
}
```

Then define its SelectionDAG mapping:

```tablegen
def : Pat<
  (add GPR:$lhs, GPR:$rhs),
  (ADDrr GPR:$lhs, GPR:$rhs)
>;
```

The conceptual meaning is:

```text
                .td file
                   |
          +--------+--------+
          |                 |
     ADDrr definition     Pat<>
          |                 |
          +--------+--------+
                   |
                   v
              llvm-tblgen
                   |
                   v
        generated instruction
          selection machinery
                   |
                   v
             compiled into llc
                   |
                   |
              USER PROGRAM
                   |
                   v
               LLVM IR
                   |
                   v
             SelectionDAG
                   |
                   v
                add
               /   \
             lhs   rhs
                   |
                   v
          generated DAG matcher
                   |
                   v
                 ADDrr
                   |
                   v
              MachineInstr
                   |
                   v
               assembly
```

That is the fundamental role of TableGen in the LLVM backend.

---

# 62. TL;DR

If you remember only this:

> **TableGen is a declarative language used to describe LLVM target information. `llvm-tblgen` processes those descriptions at LLVM build time and generates C++/tables that become part of the backend.**

The syntax revolves around:

```text
def       -> concrete record
class     -> reusable definition/template
:         -> inheritance
<...>     -> template arguments
let       -> override a field
?         -> unspecified value
multiclass -> template generating multiple records
defm      -> instantiate multiclass
list<T>   -> list
bits<N>   -> fixed-width bits
dag       -> DAG value/pattern
$foo      -> named DAG operand
Pat<>     -> instruction-selection pattern
!foo()    -> TableGen built-in expression
```

And for the backend:

```text
.td
  |
  v
llvm-tblgen
  |
  +--> register info
  +--> instruction info
  +--> instruction selector
  +--> encoders
  +--> calling conventions
  +--> scheduling tables
  |
  v
generated .inc
  |
  v
LLVM backend
```

The **next useful step** is to take one actual instruction from `llvm/lib/Target/ZSP/*.td` and trace its complete ancestry and pattern into the generated `*Gen*.inc` file. That will turn these syntax rules into something concrete.
