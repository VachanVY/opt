from typing import Any, Dict, List, TypedDict

# A Bril instruction is represented as a dictionary with string keys.
Instruction = Dict[str, Any]
BasicBlock = List[Instruction]


class Function(TypedDict):
	name: str
	instrs: List[Instruction]


class Program(TypedDict):
	functions: List[Function]