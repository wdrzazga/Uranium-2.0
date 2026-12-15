from dataclasses import dataclass

from uranium.errors import UraniumSyntaxError
from uranium.source_text import SourceText


@dataclass
class IfClause:
    condition: object
    body: str
    body_line: int


@dataclass
class IfStatement:
    clauses: list
    line: int


class IfBlockParser:
    def __init__(self, statement_parser):
        self.statement_parser = statement_parser
        self.if_keyword = "if"
        self.elseif_keyword = "elseif"
        self.else_keyword = "else"
        self.block_opener = "("

    def starts_if(self, first_word):
        return first_word == self.if_keyword

    def starts_orphan_else(self, first_word):
        return first_word in (self.elseif_keyword, self.else_keyword)

    def orphan_else_error(self, first_word, line_number):
        return UraniumSyntaxError(
            f"'{first_word}' needs an 'if' before it - write it on the same line as the closing bracket: ) {first_word} ...",
            line_number,
        )

    def parse(self, source, line_number):
        tokens = self.statement_parser.significant_tokens(source, line_number)
        text = SourceText(source)
        clauses = []
        clause_keyword, keyword_length = self.if_keyword, 1
        index = 0
        while True:
            keyword_line = self.token_line(tokens[index], line_number)
            condition_start = index + keyword_length
            opener_index = self.find_body_opener(tokens, condition_start)
            if opener_index is None:
                raise UraniumSyntaxError(f"'{clause_keyword}' needs '(' at the end of its line", keyword_line)
            closer_index = self.statement_parser.matching_bracket_index(tokens, opener_index)
            if closer_index is None:
                raise UraniumSyntaxError(f"missing ')' to close the '{clause_keyword}' block", keyword_line)
            condition_tokens = tokens[condition_start:opener_index]
            clauses.append(self.build_clause(text, clause_keyword, condition_tokens, tokens[opener_index], tokens[closer_index], keyword_line, line_number))
            index = closer_index + 1
            if index == len(tokens):
                return IfStatement(clauses, line_number)
            following_line = self.token_line(tokens[index], line_number)
            if clause_keyword == self.else_keyword:
                raise UraniumSyntaxError("nothing can follow the 'else' block", following_line)
            next_clause = self.next_clause_keyword(tokens, index)
            if next_clause is None:
                raise UraniumSyntaxError(f"unexpected '{tokens[index].string}' after the '{clause_keyword}' block", following_line)
            clause_keyword, keyword_length = next_clause

    def build_clause(self, text, clause_keyword, condition_tokens, opener, closer, keyword_line, line_number):
        is_else = clause_keyword == self.else_keyword
        if is_else and condition_tokens:
            raise UraniumSyntaxError("'else' takes no condition - did you mean 'elseif'?", keyword_line)
        if not is_else and not condition_tokens:
            raise UraniumSyntaxError(f"'{clause_keyword}' needs a condition", keyword_line)
        condition = None
        if not is_else:
            condition_text = text.between(condition_tokens[0].start, condition_tokens[-1].end)
            condition_line = self.token_line(condition_tokens[0], line_number)
            condition = self.statement_parser.compile_standalone_expression(condition_text, condition_line)
        body = text.between(opener.end, closer.start)
        return IfClause(condition, body, self.token_line(opener, line_number))

    def next_clause_keyword(self, tokens, index):
        word = tokens[index].string
        if word == self.elseif_keyword:
            return self.elseif_keyword, 1
        if word == self.else_keyword:
            has_following_if = index + 1 < len(tokens) and tokens[index + 1].string == self.if_keyword
            return (self.elseif_keyword, 2) if has_following_if else (self.else_keyword, 1)
        return None

    def find_body_opener(self, tokens, start_index):
        depth = 0
        for index in range(start_index, len(tokens)):
            token_text = tokens[index].string
            if token_text in self.statement_parser.opening_brackets:
                if depth == 0 and token_text == self.block_opener and self.ends_its_line(tokens, index):
                    return index
                depth += 1
            elif token_text in self.statement_parser.closing_brackets:
                depth -= 1
        return None

    def ends_its_line(self, tokens, index):
        is_last_token = index == len(tokens) - 1
        return is_last_token or tokens[index + 1].start[0] > tokens[index].end[0]

    def token_line(self, token, line_number):
        return line_number + token.start[0] - 1
