import math

from uranium.errors import UraniumError


def U_print(*values):
	print(*values)


def U_input(prompt=""):
	return input(str(prompt))


def create_U_eval(interpreter):
	def U_eval(source):
		code = source.read() if hasattr(source, "read") else str(source)
		try:
			return interpreter.run_source(code)
		except UraniumError as error:
			raise ValueError(f"in eval, {error}") from None

	return U_eval


MATH_FUNCTIONS = {name: value for name, value in vars(math).items() if not name.startswith("_")}

FUNCTIONS = {
	**MATH_FUNCTIONS,
	"print": U_print,
	"input": U_input
}

INTERPRETER_FUNCTIONS = {
	"eval": create_U_eval
}
