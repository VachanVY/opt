# HUMAN SLOP
import json
import sys

from CFG import (
    getBasicBlocks, getPredecessors, getSuccessors
)
from Types import *


class AnalysisPass:
    forward: bool

    def getDefs(
        BB: BasicBlock, LHS = True, order = lambda I: I
    ) -> list[Instruction]:
        """
        Definition (GEN): A definition is an instruction 
        that assigns a value to a variable
        """
        defs: list[Instruction] = []
        for Instr in order(BB.Instr):
            if "dest" in Instr:
                defs.append(Instr)
        return defs

    def getKills(
        BB: BasicBlock, LHS = True, order = lambda I: I
    ) -> list[Instruction]:
        """
        Kill (KILL): A kill is an existing definition that 
        becomes invalid because of a new assignment to the same variable
        """
        

    def getUses(
        BB: BasicBlock, LHS = True, order = lambda I: I
    ) -> list[Instruction]:
        ...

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

    def init(self, Func: Function, BBs: list[BasicBlock]) -> None:
        BBs[0].In = set(Value(arg) for arg in Func["args"])

    def merge(self, BB: BasicBlock) -> None:
        BB.In = set()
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

# TODO
class ConstPropagation(AnalysisPass):
    def __init__(self) -> None:
        super().__init__()
        self.forward = True
    
    def init(self, Func: Function, BBs: list[BasicBlock]) -> None:
        # At the start we don't know if any variables are const
        BBs[0].In = set()
    
    def __meetOp(s1: set[Value], s2: set[Value]) -> set[Value]:
        # meet operator:
        #   10 meet 10 = 10
        #   10 meet 20 = T
        #   10 meet T  = T
        ...

    def merge(self, BB: BasicBlock) -> None:
        ...

    def transfer(self, BB: BasicBlock) -> bool:
        ...

class AvailableExpressions(AnalysisPass):
    def __init__(self) -> None:
        super().__init__()
        self.forward = True

    def init(self, Func: Function, BBs: list[BasicBlock]) -> None:
        # At the start we don't know if any variables are const
        BBs[0].In = set()
    
    def merge(self, BB: BasicBlock) -> None:
        BB.In = set()
        for PrevBB in getPredecessors(BB):
            # in-place intersection
            BB.In &= PrevBB.Out

    def transfer(self, BB: BasicBlock) -> bool:
        PrevOut = BB.Out.copy()

        # Expressions generated in this BB
        exprs: set[Value] = self.getDefs(BB, LHS = False)
        # If any of the operands in the expressions is
        # redefined, then then that expression is killed
        kills: set[Value] = self.getKills(BB)

        BB.Out = exprs | (BB.In - kills)

        return BB.Out != PrevOut

class WorkListAlgo:
    def __init__(self, Pass: AnalysisPass):
        self.Pass = Pass
        self.getNextBB = getSuccessors if Pass.forward else getPredecessors

    def run(self, Func: Function):
        # Add all blocks
        BBs = getBasicBlocks(Func)
        Worklist: set[BasicBlock] = set(BBs)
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
