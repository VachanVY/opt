import sys
import json

from Types import *
from CFG import getBasicBlocks

def isCommutative(op: str):
    return op in ("add", "mul")

def isBinaryOp(op: str):
    return op in ("add", "sub", "mul", "div", "mod", "and", "or", "xor", "shl", "shr")
class LVN:
    def __init__(self, constProp: bool = False, constFold: bool = False) -> None:
        self.constProp = constProp
        self.constFold = constFold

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

            # canonicalize arg orderings if 
            # not a function call and commutative op
            if instr["op"] != "call" and isCommutative(instr["op"]):
                ret[1:] = sorted(ret[1:])

        return tuple(ret)

    def __resetTables(self):
        """LVN facts do not carry across basic blocks."""
        self.currValNum = 0
        self.rvalToUniqueVar = dict() # instrTuple to unique variable
        self.valnumToUniqueVar = dict()
        self.uniqueVarToValNum = dict()
        self.allVarToValNum = dict()
        self.valnumToRVal = dict()

    # x: int = add a b; # forget this after reassignment
    # x: int = const 0;
    def __invalidate(self, variable: str):
        for instrTuple, uniqueVar in list(self.rvalToUniqueVar.items()):
            if uniqueVar == variable:
                del self.rvalToUniqueVar[instrTuple]

    # return true if instr opcode is "id"
    def __constPropHelper(self, instr:Instruction, newInstr:Instruction):
        if instr["op"] != "id":
            return False

        idVar = instr["args"][0]
        sourceValnum = self.allVarToValNum[idVar]
        self.allVarToValNum[instr["dest"]] = sourceValnum

        sourceInstrTuple = self.valnumToRVal.get(sourceValnum)
        if sourceInstrTuple is not None and sourceInstrTuple[0] == "const":
            newInstr["op"] = "const"
            newInstr["value"] = sourceInstrTuple[1]
            newInstr.pop("args", None)

        return True

    def __lvn_helper(self, BB: BasicBlock):
        self.__resetTables()
        newBB:BasicBlock = []
        for instr in BB:
            newInstr = dict(instr)

            # Replace each argument with the canonical variable for its value.
            if "args" in instr:
                newInstr["args"] = [
                    self.valnumToUniqueVar[self.__getValNum(arg)]
                    for arg in instr["args"]
                ]

            # Only value-producing, side-effect-free instructions can be CSE'd.
            sideEffectValueProduce = "dest" not in instr or instr["op"] == "call"
            if sideEffectValueProduce:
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
                newBB.append(newInstr)
                continue

            dest = instr["dest"]
            self.__invalidate(dest)
            instrTuple = self.__getTuple(instr)

            # Common Subexpression Elimination
            if instrTuple in self.rvalToUniqueVar:
                # sum2: int = add a, b => sum2: int = id sum1
                uniqueVar = self.rvalToUniqueVar[instrTuple]
                newInstr["op"] = "id"
                newInstr["args"] = [uniqueVar]
                newInstr.pop("value", None)

                # `dest` now holds the same value as the original result.
                self.allVarToValNum[dest] = self.uniqueVarToValNum[uniqueVar]
            else:
                instrHandled = False
                # ConstPropagation
                if self.constProp:
                    instrHandled = self.__constPropHelper(instr, newInstr)

                if not instrHandled:
                    valnum = self.currValNum
                    self.currValNum += 1
                    self.rvalToUniqueVar[instrTuple] = dest
                    self.valnumToUniqueVar[valnum] = dest
                    self.uniqueVarToValNum[dest] = valnum
                    self.allVarToValNum[dest] = valnum
                    self.valnumToRVal[valnum] = instrTuple

            newBB.append(newInstr)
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

    lvn = LVN("-p" in sys.argv, "-f" in sys.argv)
    lvn(program)

    json.dump(program, sys.stdout)
