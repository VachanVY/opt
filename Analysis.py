# HUMAN SLOP
import ast
import json
import sys

from CFG import (
    getBasicBlocks, getPredecessors, getSuccessors, labelToBB
)
from Types import *


def isExpr(Instr: Instruction) -> bool:
    """Pure computations whose value can be "available" """
    return (
        "dest" in Instr and bool(Instr.get("args"))
        and Instr["op"] not in ("id", "call")
    )

def exprToValue(Instr: Instruction) -> Value:
    # add a b => "add a b"
    return Value(" ".join([Instr["op"], *Instr["args"]]))


class AnalysisPass:
    forward: bool

    def number(self, Func: Function, BBs: list[BasicBlock]) -> None:
        """
        Number every instruction of the function (1-indexed, 0 for args)
        and collect all definitions and expressions of the function.
        Also resets data flow facts from any previous run.
        """
        self.InstrNum: dict[int, int] = {}
        self.ArgDefs: list[Instruction] = [
            {"dest": arg["name"]} for arg in Func.get("args", [])
        ]
        for ArgDef in self.ArgDefs:
            self.InstrNum[id(ArgDef)] = 0
        for Num, Instr in enumerate(Func["instrs"], 1):
            self.InstrNum[id(Instr)] = Num

        self.AllDefs: list[Instruction] = list(self.ArgDefs)
        self.AllExprs: list[Instruction] = []
        for BB in BBs:
            for Instr in BB.Instrs:
                if "dest" in Instr:
                    self.AllDefs.append(Instr)
                if isExpr(Instr):
                    self.AllExprs.append(Instr)
            BB.In, BB.Out = set(), set()
        self.EntryBB = BBs[0]

    def defToValue(self, Instr: Instruction) -> Value:
        """What a definition looks like as a data flow fact"""
        return Value(Instr["dest"])

    def getDefs(
        self, BB: BasicBlock, LHS = True, order = lambda I: I
    ) -> set[Value]:
        """
        Definition (GEN): A definition is an instruction
        that assigns a value to a variable

        LHS = True:  last definition of each variable in BB
        LHS = False: expressions computed in BB whose operands
                     are not redefined later in BB
        """
        if LHS:
            # later definitions overwrite earlier ones
            lastDef: dict[str, Instruction] = {}
            for Instr in order(BB.Instrs):
                if "dest" in Instr:
                    lastDef[Instr["dest"]] = Instr
            return set(self.defToValue(I) for I in lastDef.values())

        exprs: dict[Value, Instruction] = {}
        for Instr in order(BB.Instrs):
            if isExpr(Instr):
                exprs[exprToValue(Instr)] = Instr
            if "dest" in Instr:
                # redefining an operand kills the expression,
                # (even the one just added: a = add a b)
                for Expr, ExprInstr in list(exprs.items()):
                    if Instr["dest"] in ExprInstr["args"]:
                        del exprs[Expr]
        return set(exprs.keys())

    def getKills(
        self, BB: BasicBlock, LHS = True, order = lambda I: I
    ) -> set[Value]:
        """
        Kill (KILL): A kill is an existing definition that
        becomes invalid because of a new assignment to the same variable

        The idea: if a block assigns to a variable x, then every other
        definition of x elsewhere in the function stops being valid
        once you leave that block

        TL;DR: Find the variables BB assigns to. Every instruction in
        the function (including BB) that assigns to one of those
        variables is killed

        Don't consider any sort of direction stuff here 
        (just remember the definition) like (In - Kills) or (Out - Kills) 
        that is considered in the Analysis Pass itself.

        LHS = True:  all definitions in the function of variables defined in BB
        LHS = False: all expressions in the function that use a variable
                     defined in BB
        """
        defined: set[str] = set(
            Instr["dest"] for Instr in order(BB.Instrs) if "dest" in Instr
        )
        if LHS:
            return set(
                self.defToValue(I) for I in self.AllDefs
                if I["dest"] in defined
            )
        return set(
            exprToValue(I) for I in self.AllExprs
            if any(arg in defined for arg in I["args"])
        )

    def getUses(
        self, BB: BasicBlock, LHS = True, order = lambda I: I
    ) -> set[Value]:
        """
        Use: Variables read in BB before being (re)defined in BB
        """
        uses: set[Value] = set()
        defined: set[str] = set()
        for Instr in order(BB.Instrs):
            for arg in Instr.get("args", []):
                if arg not in defined:
                    uses.add(Value(arg))
            if "dest" in Instr:
                defined.add(Instr["dest"])
        return uses

    def init(self, Func: Function, BBs: list[BasicBlock]) -> None:
        """Initialize entry or last BB according to the Pass"""
        raise NotImplementedError("Abstract Class")

    def merge(self, BB: BasicBlock) -> None:
        """Merge "outs" from predecessors to get "in" of BB"""
        raise NotImplementedError("Abstract Class")

    def transfer(self, BB: BasicBlock) -> bool:
        """Return a bollean value to indicate if "out" has changed"""
        raise NotImplementedError("Abstract Class")

class ReachingDefinations(AnalysisPass):
    def __init__(self) -> None:
        super().__init__()
        self.forward = True

    # x = 10 at line 3 => "x.3"
    def defToValue(self, Instr: Instruction) -> Value:
        return Value(f"{Instr['dest']}.{self.InstrNum[id(Instr)]}")

    def init(self, Func: Function, BBs: list[BasicBlock]) -> None:
        # Function args are defined at the entry, "x.0"
        self.EntryIn = set(self.defToValue(arg) for arg in self.ArgDefs)
        BBs[0].In = self.EntryIn.copy()

    def merge(self, BB: BasicBlock) -> None:
        BB.In = self.EntryIn.copy() if BB is self.EntryBB else set()
        for PrevBB in getPredecessors(BB):
            # in-place union
            BB.In |= PrevBB.Out

    # return: Has "out" changed?
    def transfer(self, BB: BasicBlock) -> bool:
        prevOut = BB.Out.copy()

        # New definitions of variables
        defs: set[Value] = self.getDefs(BB, LHS = True)
        # New definitions in the BB
        # which kills existing definitions
        kills: set[Value] = self.getKills(BB, LHS = True)
        BB.Out = defs | (BB.In - kills)

        return BB.Out != prevOut

class LiveVariables(AnalysisPass):
    def __init__(self) -> None:
        super().__init__()
        self.forward = False

    def init(self, Func: Function, BBs: list[BasicBlock]) -> None:
        # No variables from then will be used in the future...
        # well there is no future from here, this is the
        # last basic block! hehe
        BBs[-1].Out = set()

    def merge(self, BB: BasicBlock) -> None:
        BB.Out = set()
        for NxtBB in getSuccessors(BB):
            # in-place union
            BB.Out |= NxtBB.In

    def transfer(self, BB: BasicBlock) -> bool:
        PrevIn = BB.In.copy()

        # Used in BB but not defined in BB
        uses: set[Value] = self.getUses(BB)
        # Defined in this BB
        kills: set[Value] = self.getDefs(BB)

        # In: Variables valid at "in" that will be used in the future
        # Out: Variables valid at "out" that will be used in the future
        #  Can contain set of variables defined in BB that will be used
        #  in the future, so remove them while computing In
        BB.In = uses | (BB.Out - kills)

        return PrevIn != BB.In

# Facts are "x: 10" (x is const 10) or "x: ?" (x is not a const)
# A variable missing from the set is undefined along that path
class ConstPropagation(AnalysisPass):
    UNKNOWN = "?"

    FOLD = {
        "add": lambda a, b: a + b,
        "sub": lambda a, b: a - b,
        "mul": lambda a, b: a * b,
        # bril div truncates towards zero
        "div": lambda a, b: int(a / b) if b != 0 else ConstPropagation.UNKNOWN,
        "eq":  lambda a, b: a == b,
        "lt":  lambda a, b: a < b,
        "gt":  lambda a, b: a > b,
        "le":  lambda a, b: a <= b,
        "ge":  lambda a, b: a >= b,
        "and": lambda a, b: a and b,
        "or":  lambda a, b: a or b,
        "not": lambda a: not a,
        "id":  lambda a: a,
    }

    def __init__(self) -> None:
        super().__init__()
        self.forward = True

    def init(self, Func: Function, BBs: list[BasicBlock]) -> None:
        # At the start we don't know if any variables are const
        # (args can be anything)
        self.EntryIn = set(
            Value(f"{arg['dest']}: {self.UNKNOWN}") for arg in self.ArgDefs
        )
        BBs[0].In = self.EntryIn.copy()

    def __toDict(self, s: set[Value]) -> dict:
        Env = {}
        for V in s:
            Var, Const = V.val.split(": ", 1)
            Env[Var] = (
                self.UNKNOWN if Const == self.UNKNOWN
                else ast.literal_eval(Const)
            )
        return Env

    def __toSet(self, Env: dict) -> set[Value]:
        return set(Value(f"{Var}: {Const}") for Var, Const in Env.items())

    def __meetOp(self, s1: set[Value], s2: set[Value]) -> set[Value]:
        # meet operator:
        #   10 meet 10 = 10
        #   10 meet 20 = T
        #   10 meet T  = T
        #   (undefined) meet 10 = 10
        Env1, Env2 = self.__toDict(s1), self.__toDict(s2)
        Env = {}
        for Var in Env1.keys() | Env2.keys():
            if Var not in Env1:
                Env[Var] = Env2[Var]
            elif Var not in Env2:
                Env[Var] = Env1[Var]
            # `type` check so that 1 and True are not merged
            elif (
                Env1[Var] == Env2[Var]
                and type(Env1[Var]) is type(Env2[Var])
            ):
                Env[Var] = Env1[Var]
            else:
                Env[Var] = self.UNKNOWN
        return self.__toSet(Env)

    def __evaluate(self, Instr: Instruction, Env: dict):
        op = Instr["op"]
        if op == "const":
            return Instr["value"]
        if op not in self.FOLD:
            return self.UNKNOWN

        args = [Env.get(arg, self.UNKNOWN) for arg in Instr.get("args", [])]
        if any(arg == self.UNKNOWN for arg in args):
            return self.UNKNOWN
        return self.FOLD[op](*args)

    def merge(self, BB: BasicBlock) -> None:
        BB.In = self.EntryIn.copy() if BB is self.EntryBB else set()
        for PrevBB in getPredecessors(BB):
            BB.In = self.__meetOp(BB.In, PrevBB.Out)

    def transfer(self, BB: BasicBlock) -> bool:
        PrevOut = BB.Out.copy()

        Env = self.__toDict(BB.In)
        for Instr in BB.Instrs:
            if "dest" in Instr:
                Env[Instr["dest"]] = self.__evaluate(Instr, Env)
        BB.Out = self.__toSet(Env)

        return BB.Out != PrevOut

class AvailableExpressions(AnalysisPass):
    def __init__(self) -> None:
        super().__init__()
        self.forward = True

    def init(self, Func: Function, BBs: list[BasicBlock]) -> None:
        # Nothing is available at the start of the function
        BBs[0].In = set()
        # Optimistically assume every expression is available at
        # the "out" of every other BB, the intersection in merge
        # will drop the ones that aren't
        AllExprs = set(exprToValue(I) for I in self.AllExprs)
        for BB in BBs[1:]:
            BB.Out = AllExprs.copy()

    def merge(self, BB: BasicBlock) -> None:
        if BB is self.EntryBB:
            BB.In = set()
            return

        BB.In = None
        for PrevBB in getPredecessors(BB):
            # in-place intersection
            if BB.In is None:
                BB.In = PrevBB.Out.copy()
            else:
                BB.In &= PrevBB.Out
        # Unreachable BB (no predecessors)
        if BB.In is None:
            BB.In = set()

    def transfer(self, BB: BasicBlock) -> bool:
        PrevOut = BB.Out.copy()

        # Expressions generated in this BB
        exprs: set[Value] = self.getDefs(BB, LHS = False)
        # If any of the operands in the expressions is
        # redefined, then then that expression is killed
        kills: set[Value] = self.getKills(BB, LHS = False)

        BB.Out = exprs | (BB.In - kills)

        return BB.Out != PrevOut

class WorkListAlgo:
    def __init__(self, Pass: AnalysisPass):
        self.Pass = Pass
        self.getNextBB = getSuccessors if Pass.forward else getPredecessors

    def run(self, Func: Function):
        # Add all blocks
        BBs = getBasicBlocks(Func)
        if not BBs:
            return
        Worklist: set[BasicBlock] = set(BBs)
        # Number instructions, collect defs/exprs, reset facts
        self.Pass.number(Func, BBs)
        # Initialize Entry/Last BB according to the Pass
        # Can be the first or last BB depending on the Pass
        self.Pass.init(Func, BBs)

        while Worklist:
            BB = Worklist.pop()

            # merge "out" of predecessors to get "in" for the current BB
            self.Pass.merge(BB)

            # uses "in" and BB to get the updated "out"
            # `changed` indicates whether "out" got modified
            changed: bool = self.Pass.transfer(BB)

            if changed:
                for Succ in self.getNextBB(BB):
                    Worklist.add(Succ)

        self.dump(Func)

    def dump(self, Func: Function):
        """Print in/out of every BB to stderr (stdout has the program)"""
        def fmt(s: set[Value]) -> str:
            return ", ".join(sorted(V.val for V in s)) if s else "∅"

        print(f"@{Func['name']}", file=sys.stderr)
        for Label, BB in labelToBB.items():
            print(f"{Label}:", file=sys.stderr)
            print(f"  in:  {fmt(BB.In)}", file=sys.stderr)
            print(f"  out: {fmt(BB.Out)}", file=sys.stderr)


def strToPass(argv: str):
    match argv:
        case "reaching-definations":
            return ReachingDefinations()
        case "live-variables":
            return LiveVariables()
        case "const-propagation":
            return ConstPropagation()
        case "available-expressions":
            return AvailableExpressions()

    raise RuntimeError("Unreachable: Give correct arg")

def Analysis(Program: Program, Pass: str):
    worklistAlgo = WorkListAlgo(strToPass(Pass))

    for Func in Program["functions"]:
        worklistAlgo.run(Func)


if __name__ == "__main__":
    program = json.load(sys.stdin)

    Analysis(program, sys.argv[1])

    json.dump(program, sys.stdout)


"""         GEN            KILL
1. x = 10   x.1            x.3
2. y = 20   y.1
3. x = 30   x.3            x.1
"""

"""
@f(a: int) {                 # a.0  (argument def)
  B1:
    x = const 1              # x.1
    y = const 2              # y.2
    jmp B2
  B2:
    x = add x y              # x.3
    z = const 5              # z.4
    br cond B3 B4
  B3:
    y = const 9              # y.5
  B4:
    x = const 7              # x.6
}

AllDefs = {a.0, x.1, y.2, x.3, z.4, y.5, x.6}
defined (B2) = {"x", "z"}
Every definition of x or z in the function gets killed: {x.1, x.3, x.6, z.4}

The result includes B2's own definitions (x.3, z.4).
That's harmless because of how it's used in transfer (reaching definitions):
Out = Defs | (In - Kills)
Say In(B2) = {a.0, x.1, y.2} (what reaches from B1):

In - Kills = {a.0, x.1, y.2} - {x.1, x.3, x.6, z.4} = {a.0, y.2}. 
x.1 is gone because B2 reassigned x.
Defs(B2) = {x.3, z.4}, the last definition of each variable in B2.
Out(B2) = {a.0, y.2, x.3, z.4}
"""
