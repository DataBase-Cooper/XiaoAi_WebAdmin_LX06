"""Private positive-witness search over OWNER-lowered anchored conditions.

This extends the existing two-pattern product walk to AND conditions. It never
recognizes user input or decides runtime scores. The one native matcher must
accept every returned witness as BOTH original complete expressions.
"""
from collections import deque

from preflight_draft import _edges
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


def intersection_conditions(patterns, owner, left, right, *, state_budget=100000):
    """Find a private witness; absence/exhaustion is never a negative proof.

    Each branch has <=8 anchored conditions, so a pair has <=16. All slots,
    literal normalization and boundaries come from expr_lower. One consume
    edge per condition and independent epsilon edges give the same 0/1 BFS
    as the original walk, without enumerating a Cartesian alphabet.
    """
    if type(state_budget) is not int or not 1 <= state_budget <= 100000:
        raise Invalid('analysis_budget')
    if not 1 <= len(patterns) <= 16:
        raise Invalid('analysis_condition_capacity')
    first = (tuple((0, 0) for _ in patterns), False)
    distances, previous = {first: 0}, {first: None}
    queue, safe = deque([(first, 0)]), {}
    while queue:
        state, distance = queue.popleft()
        if distances[state] != distance:
            continue
        positions, final_safe = state
        if final_safe and all(pos[0] == len(p.segments) for p, pos in zip(patterns, positions)):
            pieces, at = [], state
            while previous[at] is not None:
                at, symbol = previous[at]
                pieces.append(symbol)
            text = ''.join(reversed(pieces))
            if not owner.accepts(left, text) or not owner.accepts(right, text):
                raise Invalid('analysis_owner_disagreement')
            return text
        moves, consume, literals = [], [], set()
        for index, (pattern, pos) in enumerate(zip(patterns, positions)):
            advancing = []
            for symbol, target in _edges(pattern, pos):
                if symbol == '':
                    new = positions[:index] + (target,) + positions[index+1:]
                    moves.append((new, ''))
                else:
                    advancing.append((symbol, target))
            # Each original segment supplies at most one consuming edge.
            if len(advancing) > 1:
                raise Invalid('analysis_expression_owner')
            if advancing:
                symbol, target = advancing[0]
                consume.append(target)
                if symbol is not None:
                    literals.add(symbol)
        if len(consume) == len(patterns) and len(literals) <= 1:
            moves.append((tuple(consume), next(iter(literals)) if literals else 'x'))
        for positions_after, char in moves:
            new_distance = distance + bool(char)
            if new_distance > 128:
                continue
            if char and char not in safe:
                safe[char] = owner.normalize(char) == char
            target = (positions_after, safe[char] if char else final_safe)
            if new_distance >= distances.get(target, 129):
                continue
            if target not in distances and len(distances) >= state_budget:
                raise Invalid('analysis_budget_exhausted')
            distances[target], previous[target] = new_distance, (state, char)
            (queue.append if char else queue.appendleft)((target, new_distance))
    return None
