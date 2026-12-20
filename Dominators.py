# HUMAN SLOP
import json
import sys
from itertools import islice

from CFG import (
    getBasicBlocks, getPredecessors, getSuccessors, labelToBB
)
from Types import *

# Implement some dominance utilities:
# - Find dominators for a function.
# - Construct the dominance tree.
# - Compute the dominance frontier.

# RPO is a toposort of a CFG with it's
# backedges removed/ignored... (DAG)
def getReversePostOrderBBs(EntryBB: BasicBlock):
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

def getDominators(rpoOrder: list[BasicBlock]):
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
#
# Why it works: strict doms of a BB form a chain (entry -> ... -> idom),
# each one dominating the next, so the deepest one has the biggest set.
#
#     A          dom(D) = {A, B, D}
#     |          strict doms of D = {A, B}
#     B          |dom(A)| = 1, |dom(B)| = 2
#    / \         => idom(D) = B
#   C   D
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

# Naive check: A dominates B iff B == A, or B can't be reached
# from the entry once A is removed from the CFG. Slow (O(N) DFS per
# query), but it follows straight from the definition.
def _naiveDominates(
    A: BasicBlock,
    B: BasicBlock,
    EntryBB: BasicBlock
) -> bool:
    if A is B:
        return True
    if A is EntryBB:
        return True

    visited: set[BasicBlock] = {A}
    worklist: list[BasicBlock] = [EntryBB]
    while worklist:
        BB = worklist.pop()
        if BB is B:
            return False
        if BB in visited:
            continue
        visited.add(BB)
        worklist.extend(getSuccessors(BB))
    return True

# Check whether dom: dict[BasicBlock, set[BasicBlock]] is correct
def test_getDominatorsFunc(
    dom: dict[BasicBlock, set[BasicBlock]],
    rpoOrder: list[BasicBlock]
):
    EntryBB: BasicBlock = rpoOrder[0]
    for B in rpoOrder:
        for A in rpoOrder:
            expected = _naiveDominates(A, B, EntryBB)
            actual = A in dom[B]
            assert expected == actual, (
                f"dom mismatch: {bbName(A)} dom {bbName(B)}: "
                f"expected {expected}, got {actual}"
            )

# Every block's ancestors in the tree (including itself) must be
# exactly its dominator set, and every reachable block (except the
# entry) must have exactly one parent.
def test_makeDominanceTree(
    domTree: DominatorTree,
    rpoOrder: list[BasicBlock]
):
    EntryBB: BasicBlock = rpoOrder[0]

    parent: dict[BasicBlock, BasicBlock] = {}
    for P, Children in domTree.items():
        for C in Children:
            assert C not in parent, f"{bbName(C)} has two parents"
            parent[C] = P

    assert EntryBB not in parent, "entry block has a parent"
    for BB in islice(rpoOrder, 1, None):
        assert BB in parent, f"{bbName(BB)} missing from dominator tree"

    for BB in rpoOrder:
        ancestors: set[BasicBlock] = {BB}
        Curr = BB
        while Curr in parent:
            Curr = parent[Curr]
            ancestors.add(Curr)
        expected = {
            A for A in rpoOrder if _naiveDominates(A, BB, EntryBB)
        }
        assert ancestors == expected, (
            f"tree ancestors of {bbName(BB)} != its dominators"
        )

# S is in DF(A) iff A dominates some predecessor of S
# and A does not strictly dominate S.
def test_getDominanceFrontier(
    dom: dict[BasicBlock, set[BasicBlock]],
    rpoOrder: list[BasicBlock]
):
    EntryBB: BasicBlock = rpoOrder[0]
    for A in rpoOrder:
        expected: set[BasicBlock] = set()
        for S in rpoOrder:
            domsAPred = any(
                _naiveDominates(A, P, EntryBB)
                for P in getPredecessors(S) if P in dom
            )
            strictlyDominated = (
                S is not A and _naiveDominates(A, S, EntryBB)
            )
            if domsAPred and not strictlyDominated:
                expected.add(S)
        actual = getDominanceFrontier(A, dom)
        assert expected == actual, (
            f"DF({bbName(A)}) mismatch: "
            f"expected {sorted(map(bbName, expected))}, "
            f"got {sorted(map(bbName, actual))}"
        )


def bbName(BB: BasicBlock) -> str:
    return next(L for L, B in labelToBB.items() if B is BB)


# Main
if __name__ == "__main__":
    program = json.load(sys.stdin)

    for Func in program["functions"]:
        BBs = getBasicBlocks(Func)
        if not BBs:
            continue

        rpoOrder = __RPO(BBs[0])
        dom = getDominators(rpoOrder)
        domTree = makeDominanceTree(dom, rpoOrder)

        print(f"@{Func['name']}")
        for BB in rpoOrder:
            print(f"  {bbName(BB)}:")
            print(f"    dom:      {sorted(map(bbName, dom[BB]))}")
            print(f"    children: {[bbName(C) for C in domTree[BB]]}")
            DomFrontier = getDominanceFrontier(BB, dom)
            print(f"    frontier: {sorted(map(bbName, DomFrontier))}")

        test_getDominatorsFunc(dom, rpoOrder)
        test_makeDominanceTree(domTree, rpoOrder)
        test_getDominanceFrontier(dom, rpoOrder)
        print("\ntests passed")
