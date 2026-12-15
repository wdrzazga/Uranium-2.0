class U_ChessBoard:
	def __init__(self, fen=None):
		self.start_fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
		self.file_letters = "abcdefgh"
		self.empty = "."
		self.piece_names = {"p": "pawn", "n": "knight", "b": "bishop", "r": "rook", "q": "queen", "k": "king"}
		self.knight_steps = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
		self.king_steps = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
		self.bishop_directions = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
		self.rook_directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
		self.promotion_pieces = "qrbn"
		self.castling_letter_by_corner = {0: "Q", 7: "K", 56: "q", 63: "k"}
		self.fifty_move_limit = 100
		self.history = []
		self.load_fen(fen or self.start_fen)

	def __repr__(self):
		return f"board({self.status()})"

	@property
	def turn(self):
		return self.side_name(self.white_to_move)

	def side_name(self, white):
		return "white" if white else "black"

	def reset(self):
		self.history = []
		self.load_fen(self.start_fen)

	def load_fen(self, fen):
		fields = str(fen).split()
		if not fields:
			raise ValueError("empty FEN")
		placement = fields[0]
		active_color = fields[1] if len(fields) > 1 else "w"
		castling = fields[2] if len(fields) > 2 else "-"
		en_passant = fields[3] if len(fields) > 3 else "-"
		ranks = placement.split("/")
		if len(ranks) != 8:
			raise ValueError("a FEN board needs 8 ranks separated by '/'")
		squares = []
		for rank_text in reversed(ranks):
			rank_squares = []
			for symbol in rank_text:
				if symbol.isdigit():
					rank_squares.extend(self.empty * int(symbol))
				elif symbol.lower() in self.piece_names:
					rank_squares.append(symbol)
				else:
					raise ValueError(f"unknown piece '{symbol}' in FEN")
			if len(rank_squares) != 8:
				raise ValueError(f"FEN rank '{rank_text}' does not have 8 squares")
			squares.extend(rank_squares)
		self.squares = squares
		self.white_to_move = active_color == "w"
		self.castling_rights = set(castling) & set("KQkq")
		self.en_passant_square = None if en_passant == "-" else self.square_index(en_passant)
		self.halfmove_clock = int(fields[4]) if len(fields) > 4 else 0
		self.fullmove_number = int(fields[5]) if len(fields) > 5 else 1

	def fen(self):
		rank_texts = []
		for rank in range(7, -1, -1):
			rank_text = ""
			empty_run = 0
			for piece in self.squares[rank * 8:rank * 8 + 8]:
				if piece == self.empty:
					empty_run += 1
					continue
				if empty_run:
					rank_text += str(empty_run)
					empty_run = 0
				rank_text += piece
			if empty_run:
				rank_text += str(empty_run)
			rank_texts.append(rank_text)
		castling = "".join(letter for letter in "KQkq" if letter in self.castling_rights) or "-"
		en_passant = "-" if self.en_passant_square is None else self.square_name(self.en_passant_square)
		active_color = "w" if self.white_to_move else "b"
		return f"{'/'.join(rank_texts)} {active_color} {castling} {en_passant} {self.halfmove_clock} {self.fullmove_number}"

	def show(self):
		for rank in range(7, -1, -1):
			print(rank + 1, " ".join(self.squares[rank * 8:rank * 8 + 8]))
		print(" ", " ".join(self.file_letters))
		print(self.status())

	def piece_at(self, square):
		piece = self.squares[self.square_index(square)]
		return None if piece == self.empty else piece

	def square_index(self, name):
		text = str(name).strip().lower()
		if len(text) != 2 or text[0] not in self.file_letters or text[1] not in "12345678":
			raise ValueError(f"'{name}' is not a square, squares go from a1 to h8")
		return (int(text[1]) - 1) * 8 + self.file_letters.index(text[0])

	def square_name(self, index):
		return f"{self.file_letters[index % 8]}{index // 8 + 1}"

	def offset(self, square, file_step, rank_step):
		file = square % 8 + file_step
		rank = square // 8 + rank_step
		if 0 <= file < 8 and 0 <= rank < 8:
			return rank * 8 + file
		return None

	def is_own(self, piece, white):
		return piece != self.empty and piece.isupper() == white

	def is_enemy(self, piece, white):
		return piece != self.empty and piece.isupper() != white

	def side_piece(self, kind, white):
		return kind.upper() if white else kind

	def move_text(self, move):
		from_square, to_square, promotion = move
		return f"{self.square_name(from_square)}{self.square_name(to_square)}{promotion or ''}"

	def pseudo_legal_moves(self, white):
		moves = []
		for square, piece in enumerate(self.squares):
			if self.is_own(piece, white):
				moves.extend(self.piece_moves(square, piece.lower(), white))
		return moves

	def piece_moves(self, square, kind, white):
		if kind == "p":
			return self.pawn_moves(square, white)
		if kind == "n":
			return self.step_moves(square, self.knight_steps, white)
		if kind == "b":
			return self.slide_moves(square, self.bishop_directions, white)
		if kind == "r":
			return self.slide_moves(square, self.rook_directions, white)
		if kind == "q":
			return self.slide_moves(square, self.bishop_directions + self.rook_directions, white)
		return self.step_moves(square, self.king_steps, white) + self.castling_moves(square, white)

	def step_moves(self, square, steps, white):
		moves = []
		for file_step, rank_step in steps:
			target = self.offset(square, file_step, rank_step)
			if target is not None and not self.is_own(self.squares[target], white):
				moves.append((square, target, None))
		return moves

	def slide_moves(self, square, directions, white):
		moves = []
		for file_step, rank_step in directions:
			target = self.offset(square, file_step, rank_step)
			while target is not None:
				piece = self.squares[target]
				if self.is_own(piece, white):
					break
				moves.append((square, target, None))
				if piece != self.empty:
					break
				target = self.offset(target, file_step, rank_step)
		return moves

	def pawn_moves(self, square, white):
		forward = 1 if white else -1
		start_rank = 1 if white else 6
		last_rank = 7 if white else 0
		moves = []
		one_step = self.offset(square, 0, forward)
		if one_step is not None and self.squares[one_step] == self.empty:
			moves.extend(self.with_promotions(square, one_step, last_rank))
			two_steps = self.offset(square, 0, 2 * forward)
			if square // 8 == start_rank and self.squares[two_steps] == self.empty:
				moves.append((square, two_steps, None))
		for file_step in (-1, 1):
			target = self.offset(square, file_step, forward)
			if target is None:
				continue
			if self.is_enemy(self.squares[target], white) or target == self.en_passant_square:
				moves.extend(self.with_promotions(square, target, last_rank))
		return moves

	def with_promotions(self, from_square, to_square, last_rank):
		if to_square // 8 != last_rank:
			return [(from_square, to_square, None)]
		return [(from_square, to_square, promotion) for promotion in self.promotion_pieces]

	def castling_moves(self, square, white):
		king_home = 4 if white else 60
		if square != king_home or self.is_attacked(king_home, not white):
			return []
		rook = self.side_piece("r", white)
		moves = []
		kingside_path = [king_home + 1, king_home + 2]
		if (
			self.has_castling_right(white, "K")
			and all(self.squares[path_square] == self.empty for path_square in kingside_path)
			and self.squares[king_home + 3] == rook
			and not any(self.is_attacked(path_square, not white) for path_square in kingside_path)
		):
			moves.append((king_home, king_home + 2, None))
		queenside_path = [king_home - 1, king_home - 2, king_home - 3]
		if (
			self.has_castling_right(white, "Q")
			and all(self.squares[path_square] == self.empty for path_square in queenside_path)
			and self.squares[king_home - 4] == rook
			and not any(self.is_attacked(path_square, not white) for path_square in queenside_path[:2])
		):
			moves.append((king_home, king_home - 2, None))
		return moves

	def has_castling_right(self, white, side_letter):
		return self.side_piece(side_letter.lower(), white) in self.castling_rights

	def is_attacked(self, square, by_white):
		pawn_rank_step = -1 if by_white else 1
		for file_step in (-1, 1):
			attacker_square = self.offset(square, file_step, pawn_rank_step)
			if attacker_square is not None and self.squares[attacker_square] == self.side_piece("p", by_white):
				return True
		if self.any_step_holds(square, self.knight_steps, {self.side_piece("n", by_white)}):
			return True
		if self.any_step_holds(square, self.king_steps, {self.side_piece("k", by_white)}):
			return True
		diagonal_attackers = {self.side_piece("b", by_white), self.side_piece("q", by_white)}
		straight_attackers = {self.side_piece("r", by_white), self.side_piece("q", by_white)}
		return (
			self.any_ray_hits(square, self.bishop_directions, diagonal_attackers)
			or self.any_ray_hits(square, self.rook_directions, straight_attackers)
		)

	def any_step_holds(self, square, steps, pieces):
		for file_step, rank_step in steps:
			target = self.offset(square, file_step, rank_step)
			if target is not None and self.squares[target] in pieces:
				return True
		return False

	def any_ray_hits(self, square, directions, pieces):
		for file_step, rank_step in directions:
			target = self.offset(square, file_step, rank_step)
			while target is not None:
				piece = self.squares[target]
				if piece != self.empty:
					if piece in pieces:
						return True
					break
				target = self.offset(target, file_step, rank_step)
		return False

	def king_square(self, white):
		king = self.side_piece("k", white)
		return self.squares.index(king) if king in self.squares else None

	def in_check(self):
		king = self.king_square(self.white_to_move)
		return king is not None and self.is_attacked(king, not self.white_to_move)

	def snapshot(self):
		return (
			list(self.squares),
			self.white_to_move,
			set(self.castling_rights),
			self.en_passant_square,
			self.halfmove_clock,
			self.fullmove_number,
		)

	def restore(self, state):
		(
			self.squares,
			self.white_to_move,
			self.castling_rights,
			self.en_passant_square,
			self.halfmove_clock,
			self.fullmove_number,
		) = (list(state[0]), state[1], set(state[2]), state[3], state[4], state[5])

	def apply(self, move):
		from_square, to_square, promotion = move
		piece = self.squares[from_square]
		white = piece.isupper()
		kind = piece.lower()
		captured = self.squares[to_square]
		self.squares[to_square] = piece
		self.squares[from_square] = self.empty
		if kind == "p" and to_square == self.en_passant_square:
			captured_pawn_square = to_square - 8 if white else to_square + 8
			captured = self.squares[captured_pawn_square]
			self.squares[captured_pawn_square] = self.empty
		if kind == "p" and to_square // 8 in (0, 7):
			self.squares[to_square] = self.side_piece(promotion or "q", white)
		if kind == "k" and abs(to_square - from_square) == 2:
			kingside = to_square > from_square
			rook_from = from_square + 3 if kingside else from_square - 4
			rook_to = from_square + 1 if kingside else from_square - 1
			self.squares[rook_to] = self.squares[rook_from]
			self.squares[rook_from] = self.empty
		if kind == "k":
			self.castling_rights -= {"K", "Q"} if white else {"k", "q"}
		for corner in (from_square, to_square):
			if corner in self.castling_letter_by_corner:
				self.castling_rights.discard(self.castling_letter_by_corner[corner])
		is_double_step = kind == "p" and abs(to_square - from_square) == 16
		self.en_passant_square = (from_square + to_square) // 2 if is_double_step else None
		self.halfmove_clock = 0 if kind == "p" or captured != self.empty else self.halfmove_clock + 1
		if not white:
			self.fullmove_number += 1
		self.white_to_move = not white

	def keeps_king_safe(self, move):
		mover_is_white = self.white_to_move
		saved_state = self.snapshot()
		self.apply(move)
		king = self.king_square(mover_is_white)
		is_safe = king is None or not self.is_attacked(king, not mover_is_white)
		self.restore(saved_state)
		return is_safe

	def legal_move_tuples(self):
		return [move for move in self.pseudo_legal_moves(self.white_to_move) if self.keeps_king_safe(move)]

	def legal_moves(self, square=None):
		moves = self.legal_move_tuples()
		if square is not None:
			from_square = self.square_index(square)
			moves = [move for move in moves if move[0] == from_square]
		return [self.move_text(move) for move in moves]

	def parse_move(self, text):
		cleaned = str(text).strip().lower()
		for separator in ("-", "x", "=", " "):
			cleaned = cleaned.replace(separator, "")
		if len(cleaned) not in (4, 5):
			raise ValueError(f"cannot read move '{text}', write it like e2e4 or e7e8q")
		from_square = self.square_index(cleaned[0:2])
		to_square = self.square_index(cleaned[2:4])
		promotion = cleaned[4] if len(cleaned) == 5 else None
		if promotion is not None and promotion not in self.promotion_pieces:
			raise ValueError(f"cannot promote to '{promotion}', choose one of q r b n")
		piece = self.squares[from_square]
		reaches_last_rank = piece.lower() == "p" and to_square // 8 in (0, 7)
		if promotion is not None and not reaches_last_rank:
			raise ValueError("only a pawn reaching the last rank can promote")
		if reaches_last_rank and promotion is None:
			promotion = "q"
		return from_square, to_square, promotion

	def explain(self, move_text):
		try:
			move = self.parse_move(move_text)
		except ValueError as error:
			return str(error)
		if self.is_game_over():
			return f"the game is over: {self.status()}"
		from_square, to_square, _ = move
		piece = self.squares[from_square]
		if piece == self.empty:
			return f"there is no piece on {self.square_name(from_square)}"
		if piece.isupper() != self.white_to_move:
			return f"it is {self.turn}'s turn"
		if move in self.legal_move_tuples():
			return "legal"
		if move in self.pseudo_legal_moves(self.white_to_move):
			return f"that move would leave the {self.turn} king in check"
		piece_name = self.piece_names[piece.lower()]
		return f"a {piece_name} on {self.square_name(from_square)} cannot move to {self.square_name(to_square)}"

	def is_legal(self, move_text):
		return self.explain(move_text) == "legal"

	def move(self, move_text):
		reason = self.explain(move_text)
		if reason != "legal":
			raise ValueError(f"illegal move {move_text}: {reason}")
		self.history.append(self.snapshot())
		self.apply(self.parse_move(move_text))

	def undo(self):
		if not self.history:
			raise ValueError("there is no move to undo")
		self.restore(self.history.pop())

	def is_checkmate(self):
		return self.in_check() and not self.legal_move_tuples()

	def is_stalemate(self):
		return not self.in_check() and not self.legal_move_tuples()

	def is_game_over(self):
		return not self.legal_move_tuples() or self.halfmove_clock >= self.fifty_move_limit

	def status(self):
		if self.is_checkmate():
			return f"checkmate - {self.side_name(not self.white_to_move)} wins"
		if self.is_stalemate():
			return "stalemate - draw"
		if self.halfmove_clock >= self.fifty_move_limit:
			return "draw by the fifty-move rule"
		check_note = ", check" if self.in_check() else ""
		return f"{self.turn} to move{check_note}"


EXPORTS = {
	"board": U_ChessBoard
}
