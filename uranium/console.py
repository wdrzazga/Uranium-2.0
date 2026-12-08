import sys

from uranium.errors import UraniumError
from uranium.multiline_collector import MultilineCollector


class Console:
    def __init__(self, interpreter):
        self.interpreter = interpreter
        self.multiline_collector = MultilineCollector()
        self.banner = "Uranium 2.0 console - type 'exit' to quit"
        self.prompt = "U> "
        self.continuation_prompt = "..> "
        self.cancelled_block_message = "(block cancelled)"
        self.exit_commands = {"exit", "quit"}
        self.line_number = 1

    def run(self):
        print(self.banner)
        while True:
            first_line = self.read_line(self.prompt)
            if first_line is None or first_line.strip() in self.exit_commands:
                return 0
            block_lines = self.read_block(first_line)
            if block_lines is None:
                print(self.cancelled_block_message)
                continue
            self.execute("\n".join(block_lines))
            self.line_number += len(block_lines)

    def read_line(self, prompt):
        try:
            return input(prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            return None

    def read_block(self, first_line):
        block_lines = [first_line]
        if not self.multiline_collector.opens_block(first_line):
            return block_lines
        while not self.multiline_collector.is_complete("\n".join(block_lines)):
            next_line = self.read_line(self.continuation_prompt)
            if next_line is None:
                return None
            block_lines.append(next_line)
        return block_lines

    def execute(self, text):
        try:
            result = self.interpreter.run_line(text, self.line_number)
        except UraniumError as error:
            print(f"Error: {error.message}", file=sys.stderr)
            return
        if result is not None:
            print(repr(result))
