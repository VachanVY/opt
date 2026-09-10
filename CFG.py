from Types import Function, BasicBlock, Program

def getBasicBlocks(function: Function) -> list[BasicBlock]:
    curr_block: list[dict] = []
    blocks: list[list[dict]] = []
    for instr in function["instrs"]:
        if "label" in instr:
            if curr_block:
                blocks.append(curr_block)
            curr_block = [instr]
        elif instr.get("op") == "label":
            if curr_block:
                blocks.append(curr_block)
            curr_block = [instr]
        elif instr.get("op") in ("jmp", "br", "ret"):
            curr_block.append(instr)
            blocks.append(curr_block)
            curr_block = []
        else:
            curr_block.append(instr)
    if curr_block:
        blocks.append(curr_block)
    return blocks
