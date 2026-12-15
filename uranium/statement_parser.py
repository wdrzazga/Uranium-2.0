import io
import keyword
import re
import tokenize
from dataclasses import dataclass

from uranium.errors import UraniumSyntaxError
from uranium.if_parser import IfBlockParser
from uranium.source_text import SourceText
from uranium.unit_literals import UnitLiteralRewriter


@dataclass
class Assignment:
    name: str
    code: object
    line: int


@dataclass
class Evaluation:
    code: object
    line: int


@dataclass
class BreakStatement:
    line: int


class StatementParser:
    def __init__(self):
        self.unit_literal_rewriter = UnitLiteralRewriter()
        self.filename = "<uranium>"
        self.forbidden_name_fragment = "__"
        self.opening_brackets = {"(", "[", "{"}
        self.closing_brackets = {")", "]", "}"}
        self.ignored_token_types = {
            tokenize.COMMENT,
            tokenize.NL,
            tokenize.NEWLINE,
            tokenize.INDENT,
            tokenize.DEDENT,
            tokenize.ENDMARKER,
        }
        self.first_word_pattern = re.compile(r"[A-Za-z_]\w*")
        self.break_keyword = "break"
        self.if_block_parser = IfBlockParser(self)

    def parse(self, text, line_number):
        original_source = text.strip()
        first_word = self.first_word(original_source)
        if self.if_block_parser.starts_if(first_word):
            return self.if_block_parser.parse(original_source, line_number)
        if self.if_block_parser.starts_orphan_else(first_word):
            raise self.if_block_parser.orphan_else_error(first_word, line_number)
        if first_word == self.break_keyword:
            return self.parse_break(original_source, line_number)
        source =self.unit_literal_rewriter.rewrite(original_source)
        tokens = self.significant_tokens(source, line_number)
        if not tokens:
            return None
        self.reject_hidden_names(tokens, line_number)
        code = SourceText(SourceText(source).until_position(tokens[-1].end))
        if self.is_assignment(tokens):
            value_tokens = tokens[2:]
            if not value_tokens:
                raise UraniumSyntaxError(f"missing value after '{tokens[0].string} ='", line_number)
            compiled = self.compile_expression(code, value_tokens, line_number)
            return Assignment(tokens[0].string, compiled, line_number)
        return Evaluation(self.compile_expression(code, tokens, line_number), line_number)

    def parse_break(self, source, line_number):
        tokens = self.significant_tokens(source, line_number)
        if len(tokens) > 1:
            raise UraniumSyntaxError("nothing can follow 'break' on the same line", line_number)
        return BreakStatement(line_number)

    def first_word(self, source):
        match = self.first_word_pattern.match(source)
        return match.group() if match else ""

    def compile_standalone_expression(self, text, line_number):
        source = self.unit_literal_rewriter.rewrite(text.strip())
        tokens = self.significant_tokens(source, line_number)
        self.reject_hidden_names(tokens, line_number)
        code = SourceText(SourceText(source).until_position(tokens[-1].end))
        return self.compile_expression(code, tokens, line_number)

    def significant_tokens(self, source, line_number):
        try:
            all_tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
        except tokenize.TokenError as error:
            message, (row, _) = error.args
            raise UraniumSyntaxError(message, line_number + row - 1) from None
        except SyntaxError as error:
            raise UraniumSyntaxError(error.msg, line_number + (error.lineno or 1) - 1) from None
        return [token for token in all_tokens if token.type not in self.ignored_token_types]

    def reject_hidden_names(self, tokens, line_number):
        for token in tokens:
            if token.type == tokenize.NAME and self.forbidden_name_fragment in token.string:
                raise UraniumSyntaxError(
                    f"names containing '__' are not allowed: '{token.string}'", line_number + token.start[0] - 1
                )

    def is_plain_name(self, token):
        return token.type == tokenize.NAME and not keyword.iskeyword(token.string)

    def is_assignment(self, tokens):
        return len(tokens) > 1 and self.is_plain_name(tokens[0]) and tokens[1].string == "="

    def compile_expression(self, code, tokens, line_number):
        if self.is_spaced_command_with_more_after_parentheses(tokens):
            command_code = self.compile_command(code, tokens)
            if command_code is not None:
                return command_code
        expression_text = code.from_position(tokens[0].start)
        try:
            return compile(expression_text, self.filename, "eval")
        except SyntaxError as error:
            command_code = self.compile_command(code, tokens)
            if command_code is None:
                error_line = line_number + tokens[0].start[0] - 1 + (error.lineno or 1) - 1
                raise UraniumSyntaxError(error.msg, error_line) from None
            return command_code

    def is_spaced_command_with_more_after_parentheses(self, tokens):
        if len(tokens) < 3 or not self.is_plain_name(tokens[0]):
            return False
        opening_parenthesis = tokens[1]
        if opening_parenthesis.string != "(" or opening_parenthesis.start == tokens[0].end:
            return False
        closing_index = self.matching_bracket_index(tokens, 1)
        return closing_index is not None and closing_index < len(tokens) - 1

    def matching_bracket_index(self, tokens, opening_index):
        depth = 0
        for index in range(opening_index, len(tokens)):
            if tokens[index].string in self.opening_brackets:
                depth += 1
            elif tokens[index].string in self.closing_brackets:
                depth -= 1
                if depth == 0:
                    return index
        return None

    def compile_command(self, code, tokens):
        if len(tokens) < 2 or not self.is_plain_name(tokens[0]):
            return None
        command_name = tokens[0].string
        arguments_text = code.from_position(tokens[0].end)
        try:
            return compile(f"{command_name}({arguments_text})", self.filename, "eval")
        except SyntaxError:
            return None
