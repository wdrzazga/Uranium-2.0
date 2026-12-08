import io
import tokenize


class MultilineCollector:
    def __init__(self):
        self.block_opener = "("
        self.ignored_token_types = {
            tokenize.COMMENT,
            tokenize.NL,
            tokenize.NEWLINE,
            tokenize.INDENT,
            tokenize.DEDENT,
            tokenize.ENDMARKER,
        }

    def opens_block(self, line):
        tokens, _ = self.read_tokens(line)
        significant_tokens = [token for token in tokens if token.type not in self.ignored_token_types]
        return bool(significant_tokens) and significant_tokens[-1].string == self.block_opener

    def is_complete(self, text):
        _, finished = self.read_tokens(text)
        return finished

    def read_tokens(self, text):
        tokens = []
        try:
            for token in tokenize.generate_tokens(io.StringIO(text).readline):
                tokens.append(token)
        except tokenize.TokenError:
            return tokens, False
        except SyntaxError:
            return tokens, True
        return tokens, True

    def group(self, lines):
        index = 0
        while index < len(lines):
            first_line_number = index + 1
            block_lines = [lines[index]]
            index += 1
            if self.opens_block(block_lines[0]):
                while index < len(lines) and not self.is_complete("\n".join(block_lines)):
                    block_lines.append(lines[index])
                    index += 1
            yield first_line_number, "\n".join(block_lines)
