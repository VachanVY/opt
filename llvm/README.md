```
                    LLVM IR
                       │
                       ▼
             SelectionDAGBuilder
                       │
                       ▼
               Generic DAG
                       │
                       ▼
              TargetLowering
             (ISelLowering.cpp)
                       │
            ┌──────────┴──────────┐
            │                     │
          Legal                Expand
            │                     │
            │              generic operations
            │              into supported ones
            └──────────┬──────────┘
                       ▼
              Legal Target DAG
                       │
                       ▼
             Instruction Selection
                       │
              ┌────────┴────────┐
              │                 │
        TableGen patterns   Custom C++
          from *.td       ISelDAGToDAG.cpp
              │                 │
              └────────┬────────┘
                       ▼
                  MachineInstr
                       │
                       ▼
                Register Allocation
                       │
                       ▼
                    Assembly
```

---

## The big picture

The SelectionDAG pipeline takes a basic block of LLVM IR and outputs a linear sequence of `MachineInstr`s. Each stage transforms a graph (DAG) representation closer to real machine instructions.

<img width="509" height="566" alt="image" src="https://github.com/user-attachments/assets/e96c65e5-033d-43ad-ac87-af3124c0bf50" />

---

## `SelectionDAGBuilder` — building the initial DAG

Lives in `SelectionDAGBuilder.cpp`. It walks each LLVM IR instruction and emits abstract `ISD::` (ISD = Instruction Selection DAG) nodes — target-independent opcodes like `ISD::ADD`, `ISD::LOAD`, `ISD::BR`, `ISD::CALL`. At this point everything is still generic; no machine instruction has been chosen. The DAG models data dependencies and side-effect ordering (via chain edges and glue edges).

---

## `TargetLowering` / `ISelLowering.cpp` — legalization

This is the big one to understand. Every target has a class like `X86TargetLowering` or `AArch64TargetLowering` that inherits from `TargetLowering`. There are two legalization passes:

**Type legalization** makes all types native to the target. If you have `i64` on a 32-bit target, it gets split into two `i32`s. Options are:
- `Promote` — use a wider type
- `Expand` — split into multiple smaller ops
- `Soften` — replace float with integer soft-float library calls

**Operation legalization** makes all operations legal for each type. Your target tells LLVM how to handle each `ISD::` opcode for each type:
- `Legal` — do nothing, the target has this natively
- `Expand` — replace with a sequence of simpler `ISD::` ops or a `__libcall`
- `Custom` — call your `LowerOperation()` hook, which returns a custom subgraph
- `Promote` — use a wider type for this op

In your target's `ISelLowering.cpp`, you populate these in the constructor with calls like:
```cpp
setOperationAction(ISD::SDIV, MVT::i32, Expand);
setOperationAction(ISD::ROTL, MVT::i32, Custom);
setLoadExtAction(ISD::SEXTLOAD, MVT::i32, MVT::i1, Promote);
```
And you implement `LowerOperation(SDValue Op, SelectionDAG &DAG)` for everything marked `Custom`. That function returns a new subgraph of `ISD::` nodes. Calling conventions, intrinsics, varargs, atomic ops — all of it lives here.

---

## `.td` files — TableGen descriptions

TableGen (the `.td` files) serves multiple purposes — register definitions, calling conventions, scheduling models — but its most critical job for instruction selection is encoding **patterns**.

In `XXXInstrInfo.td` you write instruction definitions like:

```
def ADD32rr : X86Inst<0x01, MRM_D, (outs GR32:$dst), (ins GR32:$src1, GR32:$src2),
    "add{l}\t{$src2, $dst|$dst, $src2}",
    [(set GR32:$dst, (add GR32:$src1, GR32:$src2))]>;
```

The `[(set GR32:$dst, (add GR32:$src1, GR32:$src2))]` part is a **DAG pattern** — it says "if you see an `ISD::ADD` node consuming two 32-bit registers, you can emit this instruction." TableGen reads all these patterns and generates a giant `SelectCode()` function (a state-machine matcher) that gets baked into `XXXGenDAGISel.inc`. This file is `#include`d by your `ISelDAGToDAG.cpp`.

---

## `ISelDAGToDAG.cpp` — the actual selection

Your target has a class like `X86DAGToDAGISel` that inherits from `SelectionDAGISel`. It overrides `Select(SDNode *N)`, which is called for every node in the DAG bottom-up. The method:

1. First calls the TableGen-generated `SelectCode(N)`, which tries to match the node against all the patterns in your `.td` files.
2. If `SelectCode` fails (returns `nullptr`), you fall through to hand-written selection code for complex cases TableGen can't express — things like complex addressing modes, or instructions whose selection depends on surrounding context.

The output of selection is the same DAG but with `ISD::` nodes replaced by `MachineSDNode`s, which have a specific opcode from your target (e.g. `X86::ADD32rr`). At this point operands are still in SSA virtual-register form.

---

## After selection

The **scheduler** linearizes the DAG into a list of `MachineSDNode`s respecting dependencies, trying to hide latencies (different scheduling strategies: list scheduling, VLIW packetization, etc.).

Then the emitter converts `MachineSDNode`s into actual `MachineInstr`s, which go into `MachineBasicBlock`s. From there it's register allocation, frame lowering, and finally assembly emission.

---

## Summary of responsibilities

| Component | File | What it does |
|---|---|---|
| `SelectionDAGBuilder` | `SelectionDAGBuilder.cpp` | LLVM IR → abstract `ISD::` nodes |
| `TargetLowering` | `XXXISelLowering.cpp/h` | Defines legal types/ops; custom lowering hooks |
| Type + Op legalization | (framework calls TargetLowering) | Makes all types/ops native to target |
| `DAGCombiner` | `DAGCombiner.cpp` | Peephole optimization on the DAG (runs twice) |
| `.td` files | `XXXInstrInfo.td` etc. | Describe instructions + selection patterns |
| TableGen | (code generator) | Turns `.td` patterns into `SelectCode()` |
| `ISelDAGToDAG` | `XXXISelDAGToDAG.cpp` | Pattern matches DAG → `MachineSDNode`s |
| Scheduler | Various | Orders nodes into an instruction list |

The flow is roughly: "I have abstract ops" → "make them legal" → "find patterns that cover every node" → "order them" → "emit concrete instructions."
