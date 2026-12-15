from pathlib import Path

from uranium.errors import UraniumError


class U_File:
	def __init__(self, path):
		self.path = str(path)
		self.name = Path(self.path).name
		self.encoding = "utf-8"

	def __repr__(self):
		return f"File({self.path!r})"

	def exists(self):
		return Path(self.path).is_file()

	def read(self):
		self.require_existing()
		return Path(self.path).read_text(encoding=self.encoding)

	def lines(self):
		return self.read().splitlines()

	def write(self, text):
		Path(self.path).write_text(str(text), encoding=self.encoding)

	def append(self, text):
		with open(self.path, "a", encoding=self.encoding) as file:
			file.write(str(text))

	def delete(self):
		self.require_existing()
		Path(self.path).unlink()

	def require_existing(self):
		if not self.exists():
			raise ValueError(f"file not found: {self.path}")


def create_U_Function(interpreter):
	class U_Function:
		def __init__(self, source):
			self.source = source
			self.home_scope = interpreter.current_scope()

		def __repr__(self):
			return f"function({self.source!r})"

		def __call__(self):
			try:
				return interpreter.run_source(self.code(), self.home_scope)
			except UraniumError as error:
				raise ValueError(f"in function, {error}") from None

		def code(self):
			return self.source.read() if hasattr(self.source, "read") else str(self.source)

	return U_Function


CLASSES = {
	"file": U_File
}

INTERPRETER_CLASSES = {
	"function": create_U_Function
}
