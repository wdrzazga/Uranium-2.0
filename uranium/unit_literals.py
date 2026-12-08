import io
import tokenize

from uranium.source_text import SourceText


class UnitLiteralRewriter:
    def __init__(self):
        self.opening_bracket = "["
        self.closing_bracket = "]"
        self.unit_power_symbol = "^"
        self.python_power_symbol = "**"

    def rewrite(self, source):
        try:
            tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
        except (tokenize.TokenError, SyntaxError):
            return source
        text = SourceText(source)
        rewritten_pieces = []
        copied_until = 0
        index = 0
        while index < len(tokens):
            closing_index = self.unit_literal_end(tokens, index)
            if closing_index is None:
                index += 1
                continue
            number_token = tokens[index]
            unit_expression = self.unit_expression(text, tokens[index + 1], tokens[closing_index], tokens[index + 2:closing_index])
            rewritten_pieces.append(source[copied_until:text.offset(number_token.start)])
            rewritten_pieces.append(f"({number_token.string}*({unit_expression}))")
            copied_until = text.offset(tokens[closing_index].end)
            index = closing_index + 1
        rewritten_pieces.append(source[copied_until:])
        return "".join(rewritten_pieces)

    def unit_literal_end(self, tokens, index):
        is_number = tokens[index].type == tokenize.NUMBER
        has_following_bracket = index + 1 < len(tokens) and tokens[index + 1].string == self.opening_bracket
        if not (is_number and has_following_bracket):
            return None
        depth = 0
        for closing_index in range(index + 1, len(tokens)):
            if tokens[closing_index].string == self.opening_bracket:
                depth += 1
            elif tokens[closing_index].string == self.closing_bracket:
                depth -= 1
                if depth == 0:
                    return closing_index
        return None

    def unit_expression(self, text, opening_token, closing_token, inner_tokens):
        pieces = []
        cursor = opening_token.end
        for token in inner_tokens:
            if token.type == tokenize.OP and token.string == self.unit_power_symbol:
                pieces.append(text.between(cursor, token.start))
                pieces.append(self.python_power_symbol)
                cursor = token.end
        pieces.append(text.between(cursor, closing_token.start))
        return "".join(pieces)
