# SLOPPIEST CODE I'VE EVER SEEN, UNDERSTAND LVN BETTER AND REDO THIS!!!
# MAYBE GVN INSTEAD OF JUST LVN NOW THAT YOU STUFF?
import sys
import json

from Types import *
from CFG import getBasicBlocks

def isCommutative(op: str):
    return op in ("add", "mul")

def isBinaryOp(op: str):
    return op in (
        "add", "sub", "mul", "div",
        "eq", "lt", "gt", "le", "ge",
        "and", "or",
    )

def isUnaryOp(op: str):
    return op in ("not",)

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
        # y = id x; x = ...; -> later uses of y must not be rewritten to x
        for valnum, uniqueVar in list(self.valnumToUniqueVar.items()):
            if uniqueVar == variable:
                for var, num in self.allVarToValNum.items():
                    if num == valnum and var != variable:
                        self.valnumToUniqueVar[valnum] = var
                        break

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

    def __getConst(self, valnum: int):
        rval = self.valnumToRVal.get(valnum)
        if rval is not None and rval[0] == "const":
            return rval[1]
        return None

    def __constFoldHelper(self, instrTuple):
        if not self.constFold:
            return None

        opcode = instrTuple[0]

        if isUnaryOp(opcode):
            arg_const = self.__getConst(instrTuple[1])
            if arg_const is None:
                return None
            match opcode:
                case "not":
                    return ("const", not arg_const)
                case _:
                    return None

        if isBinaryOp(opcode):

            left, right = instrTuple[1], instrTuple[2]
            left_const = self.__getConst(left)
            right_const = self.__getConst(right)

            if left_const is not None and right_const is not None:
                try:
                    match opcode:
                        case "add":
                            return ("const", left_const + right_const)
                        case "sub":
                            return ("const", left_const - right_const)
                        case "mul":
                            return ("const", left_const * right_const)
                        case "div":
                            return ("const", left_const // right_const)
                        case "eq":
                            return ("const", left_const == right_const)
                        case "lt":
                            return ("const", left_const < right_const)
                        case "gt":
                            return ("const", left_const > right_const)
                        case "le":
                            return ("const", left_const <= right_const)
                        case "ge":
                            return ("const", left_const >= right_const)
                        case "and":
                            return ("const", left_const and right_const)
                        case "or":
                            return ("const", left_const or right_const)
                except ZeroDivisionError:
                    return None

            if opcode in ("eq", "le", "ge") and left == right:
                return ("const", True)

            if opcode in ("and", "or"):
                const_val = left_const if left_const is not None else right_const
                if const_val is None:
                    return None
                if (opcode == "and" and not const_val) or (opcode == "or" and const_val):
                    return ("const", const_val)

        return None
    @staticmethod
    def last_writes(instrs: list[Instruction]):
        out = [False] * len(instrs)
        seen = set()
        for idx, instr in reversed(list(enumerate(instrs))):
            if "dest" in instr:
                dest = instr["dest"]
                if dest not in seen:
                    out[idx] = True
                    seen.add(dest)
        return out

    def __lvn_helper(self, BB: BasicBlock):
        self.__resetTables()
        newBB = BasicBlock()
        for instr, is_last_write in zip(BB.Instrs, self.last_writes(BB.Instrs)):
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
                newBB.Instrs.append(newInstr)
                continue

            dest = instr["dest"]
            self.__invalidate(dest)
            instrTuple = self.__getTuple(instr)

            foldedTuple = self.__constFoldHelper(instrTuple)
            if foldedTuple is not None:
                instrTuple = foldedTuple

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

                if instrTuple[0] == "const":
                    newInstr["op"] = "const"
                    newInstr["value"] = instrTuple[1]
                    newInstr.pop("args", None)

                if not instrHandled:
                    valnum = self.currValNum
                    self.currValNum += 1
                    var = dest if is_last_write else f"lvn.{valnum}"
                    newInstr["dest"] = var
                    self.valnumToUniqueVar[valnum] = var
                    self.uniqueVarToValNum[var] = valnum
                    self.allVarToValNum[dest] = valnum
                    self.valnumToRVal[valnum] = instrTuple
                    if instrTuple[0] != "const":
                        self.rvalToUniqueVar[instrTuple] = var

            newBB.Instrs.append(newInstr)
        return newBB

    # LVN is done on basic blocks
    def __call__(self, program: Program):
        for function in program["functions"]:
            BBs = getBasicBlocks(function)
            newBBs:list[BasicBlock] = []
            for BB in BBs:
                newBB = self.__lvn_helper(BB)
                newBBs.append(newBB)

            function["instrs"] = [instr for BB in newBBs for instr in BB.Instrs]


if __name__ == "__main__":
    program = json.load(sys.stdin)

    lvn = LVN("-p" in sys.argv, "-f" in sys.argv)
    lvn(program)

    json.dump(program, sys.stdout)
