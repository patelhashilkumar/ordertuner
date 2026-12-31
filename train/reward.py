"""How good one answer is, from 0 to 1, for reinforcement learning."""

from eval.score import parse, score, unclear_found


def reward(answer: str, want: dict) -> float:
    """Half for a fully right order, half for the share of right lines and unclear parts. Broken JSON or extra text is 0."""
    result = score(answer, want)
    if not result["valid"]:
        return 0.0
    said, asked = parse(answer)["unclear"], want["unclear"]
    found = unclear_found(said, asked)
    hit = result["hit"] + found
    lines = 2 * hit + result["extra"] + result["missed"] + len(said) + len(asked) - 2 * found
    share = 2 * hit / lines if lines else 1.0
    return 0.5 * result["exact"] + 0.5 * share
