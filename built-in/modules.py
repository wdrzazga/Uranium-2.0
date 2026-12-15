import importlib.util
from pathlib import Path

from uranium.errors import UraniumError


class U_Module:
	def __init__(self, path, contents):
		self._path = path
		self._contents = contents

	def __repr__(self):
		return f"module({str(self._path)!r})"

	def __getattr__(self, name):
		contents = self.__dict__.get("_contents", {})
		if name in contents:
			return contents[name]
		raise AttributeError(f"module {self._path.name} has no '{name}'")

	def __dir__(self):
		return list(self._contents)


def create_U_Module_loader(interpreter):
	loaded_modules = {}
	loading_paths = []
	uranium_extension = ".u"
	python_extension = ".py"
	exports_name = "EXPORTS"
	builtin_modules_directory = Path(__file__).parent / "modules"

	def source_text(source):
		return source.path if hasattr(source, "path") else str(source)

	def resolve_path(source):
		raw_path = Path(source_text(source))
		if not raw_path.suffix:
			raw_path = raw_path.with_suffix(uranium_extension)
		if raw_path.is_absolute() or not loading_paths:
			return raw_path.resolve()
		importer_directory = loading_paths[-1].parent
		return (importer_directory / raw_path).resolve()

	def find_builtin_module(source):
		name = source_text(source)
		if Path(name).name != name or Path(name).suffix:
			return None
		for extension in (python_extension, uranium_extension):
			candidate = builtin_modules_directory / f"{name}{extension}"
			if candidate.is_file():
				return candidate.resolve()
		return None

	def load_python_module(module_path):
		spec = importlib.util.spec_from_file_location(f"uranium_module_{module_path.stem}", module_path)
		python_module = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(python_module)
		exports = getattr(python_module, exports_name, None)
		if not isinstance(exports, dict):
			raise ValueError(f"module {module_path.name} has no {exports_name} dictionary")
		return dict(exports)

	def load_uranium_module(module_path):
		module_scope = {}
		loading_paths.append(module_path)
		try:
			interpreter.run_source(module_path.read_text(encoding="utf-8"), module_scope)
		except UraniumError as error:
			raise ValueError(f"in module {module_path.name}, {error}") from None
		finally:
			loading_paths.pop()
		return module_scope

	def U_module(source):
		module_path = resolve_path(source)
		if not module_path.is_file():
			module_path = find_builtin_module(source) or module_path
		if module_path in loaded_modules:
			return loaded_modules[module_path]
		if module_path in loading_paths:
			raise ValueError(f"circular module import: {module_path.name}")
		if not module_path.is_file():
			raise ValueError(f"module not found: {source_text(source)}")
		if module_path.suffix == python_extension:
			contents = load_python_module(module_path)
		else:
			contents = load_uranium_module(module_path)
		loaded_module = U_Module(module_path, contents)
		loaded_modules[module_path] = loaded_module
		return loaded_module

	return U_module


INTERPRETER_FUNCTIONS = {
	"module": create_U_Module_loader
}
