# Local interface

`GET /api/table` returns the Paladin's observation, legal actions and revision number. `POST /api/action` accepts application/json with the observation revision and an action, for example `{"revision":0,"action":{"type":"crusade","value":"W"}}`. The response is the new observation. A stale revision returns HTTP 409. Invalid actions return HTTP 400 before mutation. `POST /api/reset` takes the current revision and resets the fixture.

In Python, instantiate `VastGame(seed=42)`, use `observe("spectator")` for a public view or `legal_actions("paladin")` for the ordered action menu. Pass one action to `step`. Read `truncated` to detect the scenario boundary. Use `snapshot()` and `VastGame.restore(snapshot)` for trusted replay. The full-state inspection CLI is local to the operator.
