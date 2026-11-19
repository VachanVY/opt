from Types import Function, BasicBlock, Program

def getBasicBlocks(Function: Function) -> list[BasicBlock]:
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
    return Blocks
