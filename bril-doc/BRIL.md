# Bril: How to Use It

Bril is a small compiler intermediate representation. Bril programs are usually
written as text, converted to JSON, passed through analysis/optimization passes,
and then executed or converted back to text.

## Install the Tools

From the repository root:

```sh
cd bril

# Execute Bril programs.
deno install -g brili.ts

# Check that a Bril program is well-typed.
deno install -g brilck.ts

# Install the text format tools.
cd bril-txt
uv tool install .

# Run the test suite.
uv tool install turnt
```

The commands install executables in your `PATH`: `brili`, `brilck`,
`bril2json`, and `bril2txt`.

## Run a Bril Program

Bril's canonical format is JSON. The interpreter reads JSON from standard input:

```sh
brili < program.json
```

Most people write the easier text format first:

```sh
bril2json < program.bril > program.json
brili < program.json
```

Or use a pipe without creating an intermediate file:

```sh
bril2json < program.bril | brili
```

## Write a Python Pass

A pass is a program that reads a Bril JSON program from stdin, changes it, and
writes another Bril JSON program to stdout. Create a file such as
`my_pass.py`:

```python
import json
import sys


program = json.load(sys.stdin)

for function in program["functions"]:
	new_instructions = []
	for instruction in function["instrs"]:
		# Put the analysis or transformation here.
		new_instructions.append(instruction)
	function["instrs"] = new_instructions

json.dump(program, sys.stdout)
```

Run it like any other Unix filter:

```sh
bril2json < program.bril | python3 my_pass.py | bril2txt
```

For example, this pass removes `nop` instructions:

```python
import json
import sys


program = json.load(sys.stdin)

for function in program["functions"]:
	function["instrs"] = [
		instruction
		for instruction in function["instrs"]
		if instruction.get("op") != "nop"
	]

json.dump(program, sys.stdout)
```

For an analysis-only pass, print results to `stderr` so stdout remains valid
Bril JSON:

```python
print("instruction count:", len(function["instrs"]), file=sys.stderr)
```

## Small Example: Count `add` Instructions

Here is a complete analysis program. Save it as `count_adds.py`. It loads a
Bril JSON program, visits every function, and counts instructions whose `op`
field is `add`:

```python
import json
import sys


program = json.load(sys.stdin)
total_adds = 0

for function in program["functions"]:
		add_count = sum(
				instruction.get("op") == "add"
				for instruction in function["instrs"]
		)
		total_adds += add_count
		print(f'{function["name"]}: {add_count} add instruction(s)')

print(f"total: {total_adds} add instruction(s)")
```

Run it on the small example from the Bril repository:

```sh
curl -s https://raw.githubusercontent.com/sampsyo/bril/main/test/parse/add.json \
	| python3 count_adds.py
```

Because this is an analysis, it prints a report instead of emitting a new Bril
program. For a transforming pass, write the unchanged or modified `program`
back with `json.dump(program, sys.stdout)` and pipe the result into `brilck` or
`brili`.

### Bril JSON Basics

The top-level program has a `functions` list. Each function normally contains
`name`, `args`, and `instrs`. Instructions are dictionaries, for example:

```json
{"op": "const", "dest": "x", "type": "int", "value": 4}
{"op": "add", "dest": "y", "type": "int", "args": ["x", "x"]}
{"op": "print", "args": ["y"]}
```

Use `instruction.get("key")` because different instructions have different
fields. Value instructions often have `dest`, `type`, and `args`; constants
also have `value`; control-flow instructions use `label`, `labels`, or no
destination. Preserve labels and terminators such as `br`, `jmp`, and `ret`
unless your pass deliberately updates control flow.

## Check and Test a Pass

Check the output before running it:

```sh
bril2json < program.bril | python3 my_pass.py > optimized.json
brilck < optimized.json
brili < optimized.json
```

To inspect the result as text:

```sh
bril2txt < optimized.json
```

Run one existing test:

```sh
turnt test/interp/core/tiny.bril
```

Run the full Bril test suite from `bril/`:

```sh
make test
```

## Tool Glossary

- `bril2json`: text Bril to canonical JSON. Reads stdin and writes stdout.
- `bril2txt`: JSON Bril to human-readable text Bril.
- `brili`: reference interpreter; executes a JSON Bril program.
- `brilck`: type and control-flow checker; catches malformed pass output.
- `turnt`: test runner used by the repository's `.bril` tests.
- `ts2bril`: compiles a small TypeScript-like language into Bril.
- `make test`: runs the repository's complete test suite.

More language details: <https://capra.cs.cornell.edu/bril/>
