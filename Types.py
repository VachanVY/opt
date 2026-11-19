from typing import Any, Dict, List, Optional, TypedDict

# A Bril instruction is represented as a dictionary with string keys.
Instruction = Dict[str, Any]


class Value:
	"""A dataflow fact stored on a basic block."""


class BasicBlock:
	def __init__(self, instrs: Optional[List[Instruction]] = None) -> None:
		self.Instr: List[Instruction] = [] if instrs is None else list(instrs)
		
		self.In: List[Value] = []
		self.Out: List[Value] = []


class Function(TypedDict):
	name: str
	instrs: List[Instruction]


class Program(TypedDict):
	functions: List[Function]