"""Draw from a finite deck, replenishing it only when a draw needs cards."""


def draw_cards(deck, discard, rng, count):
    drawn = []
    for _ in range(count):
        if not deck:
            if not discard:
                break
            rng.shuffle(discard)
            deck.extend(discard)
            discard.clear()
        drawn.append(deck.pop(0))
    return drawn
