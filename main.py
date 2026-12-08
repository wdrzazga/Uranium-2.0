import importlib.util
import sys
from pathlib import Path

from uranium.console import Console
from uranium.errors import UraniumError
from uranium.interpreter import Interpreter


def load_builtin_module(path):
    spec = importlib.util.spec_from_file_location(f"uranium_builtin_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_builtin_modules():
    builtin_directory = Path(__file__).parent / "built-in"
    builtin_paths = sorted(builtin_directory.glob("*.py"))
    return [load_builtin_module(path) for path in builtin_paths if path.name != "__init__.py"]


def create_interpreter():
    builtins = {}
    interpreter_builtin_factories = {}
    for module in load_builtin_modules():
        for dictionary_name in ("FUNCTIONS", "CLASSES", "UNITS"):
            builtins.update(getattr(module, dictionary_name, {}))
        for dictionary_name in ("INTERPRETER_FUNCTIONS", "INTERPRETER_CLASSES"):
            interpreter_builtin_factories.update(getattr(module, dictionary_name, {}))
    interpreter = Interpreter(builtins)
    interpreter.add_builtins(
        {name: create_builtin(interpreter) for name, create_builtin in interpreter_builtin_factories.items()}
    )
    return interpreter


def run_file(path, interpreter):
    source = Path(path).read_text(encoding="utf-8")
    try:
        interpreter.run_source(source)
    except UraniumError as error:
        print(f"{path}: {error}", file=sys.stderr)
        return 1
    return 0


def main():
    interpreter = create_interpreter()
    if len(sys.argv) > 1:
        return run_file(sys.argv[1], interpreter)
    return Console(interpreter).run()


if __name__ == "__main__":
    sys.exit(main())

#TODO
#Wiecej jednostek