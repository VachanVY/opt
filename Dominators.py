# HUMAN SLOP
from itertools import islice

from CFG import (
    getBasicBlocks, getPredecessors, getSuccessors
)
from Types import *

# Implement some dominance utilities:
# - Find dominators for a function.
# - Construct the dominance tree.
# - Compute the dominance frontier.

# RPO is a toposort of a CFG with it's
# backedges removed/ignored... (DAG)
def __RPO(EntryBB: BasicBlock):
    visited: set[BasicBlock] = set()
    order: list[BasicBlock] = []

    def dfs(BB: BasicBlock):
        visited.add(BB)

        for NextBB in getSuccessors(BB):
            if NextBB not in visited:
                dfs(NextBB)

        # Add after visiting successors
        order.append(BB)

    dfs(EntryBB)

    return list(reversed(order))

def getDominatorsFunc(rpoOrder: list[BasicBlock]):
    # BB to Dominators
    dom: dict[BasicBlock, set[BasicBlock]] = {}
    EntryBB = rpoOrder[0]
    # AI: Start every non-entry block at "dominated by everything" (top of
    # the lattice) so the intersection can only shrink it.
    AllBBs: set[BasicBlock] = set(rpoOrder)
    for BB in rpoOrder:
        dom[BB] = set(AllBBs)
    dom[EntryBB] = {EntryBB}

    while True:
        changed = False
        for BB in islice(rpoOrder, 1, None):
            # FIXME: I know, this is expensive, better to keep the
            # predecessors stored instead of computing it on demand
            # What does llvm do?
            predDoms = [dom[P] for P in getPredecessors(BB) if P in dom]
            domBB: set[BasicBlock] = {BB} | set.intersection(*predDoms)
            if domBB != dom[BB]:
                changed |= True
                dom[BB] = domBB

        if not changed:
            break
    return dom

# My approach was, take the intersection of the predeccesors
# dom sets, then take the BB with max index in the RPO list.
# ChatGPT told a simpler method... 
# choose the strict dominator with the largest dominator set
def _getImmStrictDom(
    BB: BasicBlock, 
    dom: dict[BasicBlock, set[BasicBlock]]
) -> BasicBlock:
    StrictDom: set[BasicBlock] = dom[BB] - {BB}
    return max(StrictDom, key=lambda D: len(dom[D]))
    
def makeDominanceTree(
    dom: dict[BasicBlock, set[BasicBlock]],
    rpoOrder: list[BasicBlock]
) -> DominatorTree:
    EntryBB: BasicBlock = rpoOrder[0]
    domTree: DominatorTree = {BB: [] for BB in rpoOrder}

    for BB in islice(rpoOrder, 1, None):
        ImmStrictDomBB = _getImmStrictDom(BB, dom)
        domTree[ImmStrictDomBB].append(BB)
    
    return domTree

# DF(A) = { S | S is a successor of some block B that A dominates,
#           and A does not strictly dominate S }
def getDominanceFrontier(
    BB: BasicBlock,
    dom: dict[BasicBlock, set[BasicBlock]]
) -> set[BasicBlock]:
    DomFrontier: set[BasicBlock] = set()
    for B, domsB in dom.items():
        # Only blocks that BB dominates (including BB itself)
        if BB not in domsB:
            continue
        for S in getSuccessors(B):
            # Skip unreachable successors (no dom set) -- can't happen
            # for a reachable B, but be safe.
            if S not in dom:
                continue
            strictlyDominated = BB in dom[S] and S is not BB
            if not strictlyDominated:
                DomFrontier.add(S)
    return DomFrontier

# Devise a way to test your implementations. 
# For example, is there a way you can algorithmically confirm 
# that a block A dominates a block B? While computing these 
# sets should be cheap, checking their output could use slow, 
# naive algorithms.
