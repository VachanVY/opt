from Types import Function, BasicBlock, Program

labelToBB: dict[str, BasicBlock] = dict()

def getBasicBlocks(Function: Function) -> list[BasicBlock]:
    labelToBB.clear()

    CurrBlock = BasicBlock()
    Blocks: list[BasicBlock] = []
    for Instr in Function["instrs"]:
        if "label" in Instr or Instr.get("op") == "label":
            if CurrBlock.Instr:
                Blocks.append(CurrBlock)
            CurrBlock = BasicBlock([Instr])
        elif Instr.get("op") in ("jmp", "br", "ret"):
            CurrBlock.Instr.append(Instr)
            Blocks.append(CurrBlock)
            CurrBlock = BasicBlock()
        else:
            CurrBlock.Instr.append(Instr)
    if CurrBlock.Instr:
        Blocks.append(CurrBlock)

    for Idx, BB in enumerate(Blocks):
        labelToBB[BB.Instr[0].get("label", f"_bb{Idx}")] = BB
    return Blocks


# O(N) O(N)
def getSuccessors(BB: BasicBlock) -> list[BasicBlock]:
    Last = BB.Instr[-1] if BB.Instr else {}
    Op = Last.get("op")
    if Op in ("jmp", "br"):
        # jmp has one label, br has two (true, false).
        return [labelToBB[L] for L in Last.get("labels", [])]
    if Op == "ret":
        return []

    Blocks = list(labelToBB.values())
    Idx = next(I for I, B in enumerate(Blocks) if B is BB)
    return [Blocks[Idx + 1]] if Idx + 1 < len(Blocks) else []

# O(N^2) O(N)
def getPredecessors(BB: BasicBlock) -> list[BasicBlock]:
    return [
        Pred for Pred in labelToBB.values()
        if any(Succ is BB for Succ in getSuccessors(Pred))
    ]
