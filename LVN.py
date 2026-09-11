import sys
import json

from Types import *
from CFG import getBasicBlocks
  
class LVN:
    def __getValNum(self, arg:str):
        """get a unique value number for arg"""
        if arg not in self.allVarToValNum:
            valnum = self.currValNum
            self.currValNum += 1
            # update the table
            self.allVarToValNum[arg] = valnum
            self.valnumToUniqueVar[valnum] = arg
            self.uniqueVarToValNum[arg] = valnum
        else:
            valnum:int = self.allVarToValNum[arg]
        return valnum

    # add a, b => (add, #1, #2)
    # const 4 => (const, 4)
    # print a => (print, #1)
    def __getTuple(self, instr: Instruction):
        op = instr["op"]
        ret = [op]
        if op == "const":
            ret.append(instr["value"])
        else: # function call or binop
            for arg in instr.get("args", []):
                ret.append(self.__getValNum(arg))

        return tuple(ret)

    def __resetTables(self):
        """LVN facts do not carry across basic blocks."""
        self.currValNum = 0
        self.rvalToUniqueVar = dict() # instrTuple to unique variable
        self.valnumToUniqueVar = dict()
        self.uniqueVarToValNum = dict()
        self.allVarToValNum = dict()

    def __invalidate(self, variable: str):
        """Forget expressions whose only known copy was overwritten."""
        for instrTuple, uniqueVar in list(self.rvalToUniqueVar.items()):
            if uniqueVar == variable:
                del self.rvalToUniqueVar[instrTuple]

    def __lvn_helper(self, BB: BasicBlock):
        self.__resetTables()
        newBB:BasicBlock = []
        for instr in BB:
            new_instr = dict(instr)

            # Replace each argument with the canonical variable for its value.
            if "args" in instr:
                new_instr["args"] = [
                    self.valnumToUniqueVar[self.__getValNum(arg)]
                    for arg in instr["args"]
                ]

            # Only value-producing, side-effect-free instructions can be CSE'd.
            isValue = "dest" in instr and instr["op"] != "call"
            if not isValue:
                # A call result is a new, unknown value, but it still clobbers
                # a previous definition of its destination.
                if "dest" in instr:
                    dest = instr["dest"]
                    self.__invalidate(dest)
                    valnum = self.currValNum
                    self.currValNum += 1
                    self.valnumToUniqueVar[valnum] = dest
                    self.uniqueVarToValNum[dest] = valnum
                    self.allVarToValNum[dest] = valnum
                newBB.append(new_instr)
                continue

            dest = instr["dest"]
            self.__invalidate(dest)
            instrTuple = self.__getTuple(instr)

            if instrTuple in self.rvalToUniqueVar:
                # sum2: int = add a, b => sum2: int = id sum1
                uniqueVar = self.rvalToUniqueVar[instrTuple]
                new_instr["op"] = "id"
                new_instr["args"] = [uniqueVar]
                new_instr.pop("value", None)

                # `dest` now holds the same value as the original result.
                self.allVarToValNum[dest] = self.uniqueVarToValNum[uniqueVar]
            else:
                # This is the first computation of this value in the block.
                valnum = self.currValNum
                self.currValNum += 1
                self.rvalToUniqueVar[instrTuple] = dest
                self.valnumToUniqueVar[valnum] = dest
                self.uniqueVarToValNum[dest] = valnum
                self.allVarToValNum[dest] = valnum

            newBB.append(new_instr)
        return newBB


    # LVN is done on basic blocks
    def __call__(self, program: Program):
        for function in program["functions"]:
            BBs = getBasicBlocks(function)
            newBBs:list[BasicBlock] = []
            for BB in BBs:
                newBB = self.__lvn_helper(BB)
                newBBs.append(newBB)

            function["instrs"] = [instr for BB in newBBs for instr in BB]


if __name__ == "__main__":
    program = json.load(sys.stdin)

    lvn = LVN()
    lvn(program)

    json.dump(program, sys.stdout)
