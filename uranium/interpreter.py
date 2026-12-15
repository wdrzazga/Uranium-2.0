from uranium.control_flow import BreakSignal, ControlSignal
from uranium.errors import UraniumError, UraniumRuntimeError
from uranium.if_parser import IfStatement
from uranium.multiline_collector import MultilineCollector
from uranium.statement_parser import Assignment, BreakStatement, Evaluation, StatementParser


class Interpreter:
    def __init__(self, builtins):
        self.statement_parser = StatementParser()
        self.multiline_collector = MultilineCollector()
        self.global_namespace = {"__builtins__": {}, **builtins}
        quantity_function_name = self.statement_parser.unit_literal_rewriter.quantity_function_name
        self.global_namespace[quantity_function_name] = self.build_quantity
        self.scope_stack = [{}]
        self.assignment_naming_method = "named_by_assignment"
        self.running_program_count = 0
        self.statement_runners = {
            Assignment: self.run_assignment,
            Evaluation: self.run_evaluation,
            IfStatement: self.run_if,
            BreakStatement: self.run_break,
        }

    def enter_program(self):
        self.running_program_count += 1

    def exit_program(self):
        self.running_program_count -= 1

    def is_running_program(self):
        return self.running_program_count > 0

    def build_quantity(self, number, unit):
        return number * unit

    def add_builtins(self, builtins):
        self.global_namespace.update(builtins)

    def current_scope(self):
        return self.scope_stack[-1]

    def run_source(self, source, scope=None):
        if scope is None:
            return self.run_source_lines(source)
        self.scope_stack.append(scope)
        try:
            return self.run_source_lines(source)
        finally:
            self.scope_stack.pop()

    def run_source_lines(self, source, first_line_number=1):
        last_value = None
        for line_number, text in self.multiline_collector.group(source.splitlines()):
            last_value = self.run_line(text, first_line_number + line_number - 1)
        return last_value

    def run_if(self, statement):
        for clause in statement.clauses:
            if clause.condition is None or self.evaluate(clause.condition, clause.body_line):
                self.run_source_lines(clause.body, clause.body_line)
                return None
        return None

    def run_line(self, text, line_number):
        statement = self.statement_parser.parse(text, line_number)
        if statement is None:
            return None
        return self.statement_runners[type(statement)](statement)

    def run_assignment(self, statement):
        value = self.evaluate(statement.code, statement.line)
        name_value = getattr(value, self.assignment_naming_method, None)
        if callable(name_value):
            value = name_value(statement.name)
        self.current_scope()[statement.name] = value
        return None

    def run_evaluation(self, statement):
        return self.evaluate(statement.code, statement.line)

    def run_break(self, statement):
        if not self.is_running_program():
            raise UraniumRuntimeError("break can only be used inside a program", statement.line)
        raise BreakSignal()

    def evaluate(self, code, line_number):
        try:
            return eval(code, self.global_namespace, self.current_scope())
        except (UraniumError, ControlSignal):
            raise
        except NameError as error:
            raise UraniumRuntimeError(f"unknown name '{error.name}'", line_number) from None
        except ZeroDivisionError:
            raise UraniumRuntimeError("division by zero", line_number) from None
        except Exception as error:
            raise UraniumRuntimeError(str(error), line_number) from error
