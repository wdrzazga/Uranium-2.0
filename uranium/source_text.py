class SourceText:
    def __init__(self, text):
        self.text = text
        self.line_start_offsets = [0]
        for index, character in enumerate(text):
            if character == "\n":
                self.line_start_offsets.append(index + 1)

    def offset(self, position):
        row, column = position
        return self.line_start_offsets[row - 1] + column

    def from_position(self, position):
        return self.text[self.offset(position):]

    def until_position(self, position):
        return self.text[:self.offset(position)]

    def between(self, start_position, end_position):
        return self.text[self.offset(start_position):self.offset(end_position)]
