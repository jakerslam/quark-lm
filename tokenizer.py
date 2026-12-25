"""Small character and byte-pair tokenizers, implemented for learning."""

import re
from collections import Counter


class CharacterTokenizer:
    """Map each character in the training text to one integer token."""

    unknown_token = "<unk>"

    def __init__(self, characters: list[str]):
        self.characters = sorted(set(characters) - {self.unknown_token})
        self.tokens = [self.unknown_token, *self.characters]
        self.token_to_id = {token: index for index, token in enumerate(self.tokens)}

    @classmethod
    def from_text(cls, text: str) -> "CharacterTokenizer":
        return cls(list(text))

    @classmethod
    def from_dict(cls, data: dict) -> "CharacterTokenizer":
        return cls(data["characters"])

    def to_dict(self) -> dict:
        return {"kind": "character", "characters": self.characters}

    @property
    def vocab_size(self) -> int:
        return len(self.tokens)

    def encode(self, text: str) -> list[int]:
        return [self.token_to_id.get(character, 0) for character in text]

    def decode(self, token_ids: list[int]) -> str:
        return "".join(
            "\ufffd" if token_id == 0 else self.tokens[token_id]
            for token_id in token_ids
        )


class BPETokenizer:
    """A compact BPE tokenizer that merges frequent adjacent character pieces."""

    unknown_token = "<unk>"
    piece_pattern = re.compile(r"\s+|[^\s]+", re.UNICODE)

    def __init__(self, tokens: list[str], merges: list[tuple[str, str]]):
        self.tokens = list(tokens)
        self.token_to_id = {token: index for index, token in enumerate(self.tokens)}
        self.merges = list(merges)
        self.merge_rank = {pair: rank for rank, pair in enumerate(self.merges)}

    @classmethod
    def train(
        cls, text: str, vocab_size: int = 512, max_piece_types: int = 30_000
    ) -> "BPETokenizer":
        piece_counts = Counter(cls.piece_pattern.findall(text))
        common_pieces = piece_counts.most_common(max_piece_types)
        sequences = {piece: list(piece) for piece, _ in common_pieces}

        initial_characters = sorted({character for piece in sequences for character in piece})
        tokens = [cls.unknown_token, *initial_characters]
        token_to_id = {token: index for index, token in enumerate(tokens)}
        merges: list[tuple[str, str]] = []

        while len(tokens) < vocab_size and len(merges) < vocab_size * 2:
            pair_counts: Counter[tuple[str, str]] = Counter()
            for piece, sequence in sequences.items():
                frequency = piece_counts[piece]
                for pair in zip(sequence, sequence[1:]):
                    pair_counts[pair] += frequency
            if not pair_counts:
                break

            best_pair = max(pair_counts, key=pair_counts.get)
            merged_piece = best_pair[0] + best_pair[1]
            merges.append(best_pair)
            if merged_piece not in token_to_id:
                token_to_id[merged_piece] = len(tokens)
                tokens.append(merged_piece)

            for piece, sequence in sequences.items():
                merged_sequence = []
                index = 0
                while index < len(sequence):
                    if (
                        index + 1 < len(sequence)
                        and (sequence[index], sequence[index + 1]) == best_pair
                    ):
                        merged_sequence.append(merged_piece)
                        index += 2
                    else:
                        merged_sequence.append(sequence[index])
                        index += 1
                sequences[piece] = merged_sequence

        return cls(tokens, merges)

    @classmethod
    def from_dict(cls, data: dict) -> "BPETokenizer":
        merges = [tuple(pair) for pair in data["merges"]]
        return cls(data["tokens"], merges)

    @property
    def vocab_size(self) -> int:
        return len(self.tokens)

    def to_dict(self) -> dict:
        return {
            "kind": "bpe",
            "tokens": self.tokens,
            "merges": [list(pair) for pair in self.merges],
        }

    def encode(self, text: str) -> list[int]:
        token_ids = []
        for piece in self.piece_pattern.findall(text):
            sequence = list(piece)
            while len(sequence) > 1:
                ranked_pairs = [
                    (self.merge_rank[pair], index, pair)
                    for index, pair in enumerate(zip(sequence, sequence[1:]))
                    if pair in self.merge_rank
                ]
                if not ranked_pairs:
                    break
                _, _, best_pair = min(ranked_pairs)
                merged_sequence = []
                index = 0
                while index < len(sequence):
                    if (
                        index + 1 < len(sequence)
                        and (sequence[index], sequence[index + 1]) == best_pair
                    ):
                        merged_sequence.append(best_pair[0] + best_pair[1])
                        index += 2
                    else:
                        merged_sequence.append(sequence[index])
                        index += 1
                sequence = merged_sequence
            token_ids.extend(self.token_to_id.get(token, 0) for token in sequence)
        return token_ids

    def decode(self, token_ids: list[int]) -> str:
        return "".join(
            "\ufffd" if token_id == 0 else self.tokens[token_id]
            for token_id in token_ids
        )


def load_tokenizer(data: dict) -> CharacterTokenizer | BPETokenizer:
    if data.get("kind") == "bpe" or "merges" in data:
        return BPETokenizer.from_dict(data)
    return CharacterTokenizer.from_dict(data)

