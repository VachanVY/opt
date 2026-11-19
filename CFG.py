from Types import Function, BasicBlock, Program

def getBasicBlocks(function: Function) -> list[BasicBlock]:
    curr_block = BasicBlock()
    blocks: list[BasicBlock] = []
    for instr in function["instrs"]:
        if "label" in instr or instr.get("op") == "label":
            if curr_block.Instr:
                blocks.append(curr_block)
            curr_block = BasicBlock([instr])
        elif instr.get("op") in ("jmp", "br", "ret"):
            curr_block.Instr.append(instr)
            blocks.append(curr_block)
            curr_block = BasicBlock()
        else:
            curr_block.Instr.append(instr)
    if curr_block.Instr:
        blocks.append(curr_block)
    return blocks
