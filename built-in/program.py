import re

from uranium.control_flow import BreakSignal, GotoSignal
from uranium.errors import UraniumError


def create_U_Program(interpreter):
	class U_Program:
		def __init__(self, source=""):
			self.lines = {}
			self.numbered_line_pattern = re.compile(r"\s*(\d+)\s?(.*)")
			text = source.read() if hasattr(source, "read") else str(source)
			for raw_line in text.splitlines():
				if raw_line.strip():
					self.add_numbered_line(raw_line)

		def __repr__(self):
			return f"program({len(self.lines)} lines)"

		def add_numbered_line(self, raw_line):
			match = self.numbered_line_pattern.fullmatch(raw_line)
			if match is None:
				raise ValueError(f"program lines must start with a number: {raw_line.strip()!r}")
			self.line(int(match.group(1)), match.group(2))

		def line(self, number, code=""):
			if not isinstance(number, int) or number < 0:
				raise ValueError(f"line numbers must be whole numbers from 0 up, got {number!r}")
			code_text = str(code)
			if "\n" in code_text:
				raise ValueError("one numbered line can hold only one line of code")
			self.lines[number] = code_text

		def delete(self, number):
			if number not in self.lines:
				raise ValueError(f"program has no line {number}")
			del self.lines[number]

		def list(self):
			for number in sorted(self.lines):
				print(number, self.lines[number])

		def run(self, start_line=None):
			statements, statement_index_by_line, lines_inside_blocks = self.build_statements()
			position = 0 if start_line is None else self.position_of(start_line, statement_index_by_line, lines_inside_blocks)
			current_line = None
			interpreter.enter_program()
			try:
				while position < len(statements):
					current_line, text = statements[position]
					try:
						interpreter.run_line(text, current_line)
						position += 1
					except GotoSignal as jump:
						position = self.position_of(jump.target_line, statement_index_by_line, lines_inside_blocks)
			except BreakSignal:
				return None
			except UraniumError as error:
				raise ValueError(f"in program, {error}") from None
			except KeyboardInterrupt:
				raise ValueError(f"program stopped with Ctrl+C at line {current_line}") from None
			finally:
				interpreter.exit_program()
			return None

		def build_statements(self):
			numbers = sorted(self.lines)
			statements = []
			lines_inside_blocks = set()
			index = 0
			while index < len(numbers):
				first_number = numbers[index]
				block_lines = [self.lines[first_number]]
				index += 1
				if interpreter.multiline_collector.opens_block(block_lines[0]):
					while index < len(numbers) and not interpreter.multiline_collector.is_complete("\n".join(block_lines)):
						block_lines.append(self.lines[numbers[index]])
						lines_inside_blocks.add(numbers[index])
						index += 1
				statements.append((first_number, "\n".join(block_lines)))
			statement_index_by_line = {number: position for position, (number, _) in enumerate(statements)}
			return statements, statement_index_by_line, lines_inside_blocks

		def position_of(self, target_line, statement_index_by_line, lines_inside_blocks):
			if target_line in statement_index_by_line:
				return statement_index_by_line[target_line]
			if target_line in lines_inside_blocks:
				raise ValueError(f"cannot goto line {target_line}, it is inside a block - jump to the line that opens the block")
			raise ValueError(f"cannot goto line {target_line}, the program has no such line")

	return U_Program


def create_U_goto(interpreter):
	def U_goto(line_number):
		if not interpreter.is_running_program():
			raise ValueError("goto can only be used inside a program")
		if not isinstance(line_number, int):
			raise ValueError(f"goto needs a line number, got {line_number!r}")
		raise GotoSignal(line_number)

	return U_goto


INTERPRETER_CLASSES = {
	"program": create_U_Program
}

INTERPRETER_FUNCTIONS = {
	"goto": create_U_goto
}
