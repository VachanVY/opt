from typing import (
	Any, Dict, List, Optional, TypedDict, 
)

# A Bril instruction is represented as a dictionary with string keys.
Instruction = Dict[str, Any]


class Value:
	"""A dataflow fact stored on a basic block."""
	def __init__(self, val: str = "") -> None:
		self.val = val

	def __hash__(self): return hash(self.val)

	def __eq__(self, other: Value, /) -> bool:
		return self.val == other.val

# TODO: We can only keep results of one analysis at a time
# with this design, how can we change this to keep results
# of multiple analysis pass? Do we even need it?
class BasicBlock:
	def __init__(self, Instrs: Optional[List[Instruction]] = None) -> None:
		self.Instrs: List[Instruction] = [] if Instrs is None else list(Instrs)
		
		self.In: set[Value] = set()
		self.Out: set[Value] = set()


class Function(TypedDict):
	name: str
	instrs: List[Instruction]


class Program(TypedDict):
	functions: List[Function]


DominatorTree = dict[BasicBlock, list[BasicBlock]]
