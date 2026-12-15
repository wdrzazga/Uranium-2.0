class ControlSignal(Exception):
    pass


class GotoSignal(ControlSignal):
    def __init__(self, target_line):
        super().__init__(f"goto {target_line}")
        self.target_line = target_line


class BreakSignal(ControlSignal):
    def __init__(self):
        super().__init__("break")
