from vast.core.engine import Action, VastGame

game = VastGame(seed=42)
for action in (
    Action("crusade", "W"),
    Action("orient", "0"),
    Action("prepare"),
    Action("prepare"),
    Action("attack"),
):
    print(game.step(action)["events"][-1]["text"])
print(game.observe()["grit"], "Grit")
