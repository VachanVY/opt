"""
v1: if any variable is not used doesnt produce any side effects
remove the instruction
Done on a per function basis

v2: if a variable is defined but not used and before it's used
it's assigned again then remove the previous instruction
Done on a per basic block basis
"""
import json
import sys

from Types import *
from CFG import getBasicBlocks

def __dce_v1(function: Function) -> bool:
    changed = False
    used = set()
    for instr in function["instrs"]:
        # uses
        for arg in instr.get("args", []):
            used.add(arg)

    for instr in function["instrs"][:]:
        if "dest" in instr and instr["dest"] not in used:
            function["instrs"].remove(instr)
            changed = True
    return changed

def __dce_v2_helper(BB: BasicBlock) -> bool:
    changed = False
    # variable : instruction
    # keeps track of most recent definition of a variable in the basic block
    last_def = dict()
    to_remove = []
    
    for instr in BB.Instrs:
        # if a variable is used, remove from last_def
        for arg in instr.get("args", []):
            if arg in last_def:
                del last_def[arg]

        # if a var is in last_def, it means it was not used
        # before redefining it, so we can remove the previous definition
        if "dest" in instr and instr["dest"] in last_def:
            to_remove.append(last_def[instr["dest"]])
            changed = True

        # update last_def with the current instruction
        if "dest" in instr:
            last_def[instr["dest"]] = instr
    
    # Remove collected instructions after iteration
    for instr in to_remove:
        BB.Instrs.remove(instr)
    
    return changed

def __dce_v2(function: Function) -> bool:
    BBs: list[BasicBlock] = getBasicBlocks(function)
    changed = False
    for BB in BBs:
        changed |= __dce_v2_helper(BB)
    
    # Rebuild function["instrs"] from the modified basic blocks
    if changed:
        new_instrs = []
        for BB in BBs:
            new_instrs.extend(BB.Instrs)
        function["instrs"] = new_instrs
    
    return changed

def DCE(program: Program) -> None:
    """Default DCE (tdce): runs v1 in multiple passes until fixpoint"""
    for function in program["functions"]:
        changed = True
        while changed:
            changed = __dce_v1(function)
    return

def DCE_pass(program: Program) -> None:
    """Single pass of DCE (v1 only)"""
    for function in program["functions"]:
        __dce_v1(function)
    return

def DCE_v2_multi(program: Program) -> None:
    """Multi-pass with v2 (v1 + v2 in loop) - tdce+"""
    for function in program["functions"]:
        changed = True
        while changed:
            changed = __dce_v1(function)
            changed |= __dce_v2(function)
    return

def DCE_dkp(program: Program) -> None:
    """Drop-killed locals (v2 only, single pass) - dkp"""
    for function in program["functions"]:
        __dce_v2(function)
    return


if __name__ == "__main__":
    program = json.load(sys.stdin)
    
    # Check for mode argument
    mode = "tdce"  # default mode
    if len(sys.argv) > 1:
        mode = sys.argv[1]
    
    if mode == "tdcep":
        DCE_pass(program)
    elif mode == "tdce+":
        DCE_v2_multi(program)
    elif mode == "dkp":
        DCE_dkp(program)
    else:
        # default: tdce (v1 in loop)
        DCE(program)

    json.dump(program, sys.stdout)
