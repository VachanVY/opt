from Types import *
from CFG import getPredecessors, getSuccessors
from Dominators import (
    getReversePostOrderBBs,
    getDominators,
)
# from Analysis import ...

def __getNodesInCycle(
    EntryBB: BasicBlock
) -> Optional[tuple[BasicBlock, BasicBlock]]:
    # not in dict, not visited
    # 1: visited, same path
    # 2: visited, diff path
    visited: dict[BasicBlock, int] = {}

    def dfs(BB: BasicBlock):
        # In recursion stack path
        visited[BB] = 1

        for IterBB in getSuccessors(BB):
            # IterBB in recursion stack path;
            # met again... cycle
            if (IterBB in visited[IterBB] and
                visited[IterBB] == 1):
                # (latch, header)
                return (BB, IterBB)
            
            # IterBB visited but not in the recursion
            # stack path... not a cycle
            if (IterBB in visited[IterBB] and 
                visited[IterBB] == 2):
                return None
            
            if (BackEdgesBB := dfs(IterBB)) is not None:
                return BackEdgesBB

        # Done with recursion for this BB
        visited[BB] = 2
        return None
    
    return dfs(EntryBB)


def getLoopBlocks(
    EntryBB: BasicBlock, BBs: list[BasicBlock],
    Dom: dict[BasicBlock, set[BasicBlock]]):
    # Detect a cycle in the CFG
    BackEdgesBB = __getNodesInCycle(EntryBB)
    if BackEdgesBB is None:
        return None

    # Still not confirmed if it's a loop
    (LatchBB, HeaderBB) = BackEdgesBB

    # See if the header dominates the latch
    # If yes, blocks from the header to latch for the loop blocks
    if LatchBB not in Dom[HeaderBB]:
        return None

    LoopBlocks: set[BasicBlock] = {HeaderBB, LatchBB}
    worklist: list[BasicBlock] = [LatchBB]
    while worklist:
        BB = worklist.pop()

        for PredBB in getPredecessors(BB):
            if PredBB not in LoopBlocks:
                LoopBlocks.add(PredBB)

                if PredBB != HeaderBB:
                    worklist.append(PredBB)
    # NOTE: Do we need it in RPO order or anything that?
    return LoopBlocks

# Instructions which have operands defined outside of the loop blocks
# will be moved out to the preheader of the loop.
# Cannonicalize the Loop to have "one" preheader before doing the above
def LICM():
    ...

