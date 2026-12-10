---
myst:
  html_meta:
    description: "New maverick.utils.get_builtin_players() lists the player classes that ship with Maverick; two player registry bugs are fixed on the way."
---

# Listing the built-in players and fixing the player registries

| | |
|---|---|
| **Date** | 2026-12-10 |
| **PR / Issues** | #120 |
| **Version** | Unreleased |
| **Breaking** | No |

## Summary

`maverick.utils.get_builtin_players()` returns the player classes that ship with
Maverick, keyed by class name and sorted by name. Every `Player` subclass already
registered itself in `maverick._registered_players.registered_players` when it was
defined, but nothing read that registry. The new function reads it and keeps only the
concrete classes defined inside the `maverick` package, so bots written by users, in
tests or in other packages are left out. Two registry bugs are fixed along the way: a
class with the same name as a built-in bot no longer replaces it in the registry, and a
subclass no longer takes its parent's place in `Player.get_by_uid()`.

## Details

### Changes

- `src/maverick/utils/registry.py`: the new `get_builtin_players()` function, exported
  from `maverick.utils` and listed in the API reference under Utilities.
- `src/maverick/player.py`: `PlayerMeta` keys `registered_players` by
  `module.qualname` instead of the bare class name, and registers a class in the uid
  registry only if `cls_uid` is in its own class body.
- `tests/test_registry.py`: checks that the result matches `maverick.players.__all__`,
  is sorted, and leaves out `Player`, classes defined outside the package and a
  user class named `CallBot`.
- `tests/test_cls_uid.py`: a subclass that inherits `cls_uid` does not replace its parent
  in `Player.get_by_uid()`, and one that sets its own `cls_uid` is registered under it.

### Breaking changes and migration

None for public code. A subclass that relied on inheriting its parent's uid is no longer
returned by `Player.get_by_uid()` for that uid; it can set a `cls_uid` of its own.

### Design decisions and alternatives considered

- **Filter by module, not by a list.** A class counts as built-in when its
  `__module__` is `maverick` or starts with `maverick.`. New bots added to the package
  show up without changing the function.
- **Abstract classes are left out.** `Player` itself is in the registry, because the
  metaclass only skips classes with `ABC` among their direct bases. It cannot be
  instantiated, so it is not returned.
- **`maverick.players` is imported inside the function.** The built-in players are only
  registered once their modules are imported, and they import `maverick.utils`
  themselves, so a module-level import would be circular.
- **Registry keyed by `module.qualname`.** Keyed by class name alone, a user's own
  `CallBot` replaced the built-in one, which then went missing from
  `get_builtin_players()`. The result of `get_builtin_players()` is still keyed by the
  short class name, which is unique within the package. Nothing else reads
  `registered_players`, so the new keys affect no other code.
- **Only a class's own `cls_uid` is registered.** `cls_uid` identifies one class, but
  class attributes are inherited, so `class MyBot(CallBot)` used to replace `CallBot`
  under `CallBot`'s uid. Reading `cls_uid` from the class body instead of with
  `getattr` keeps each uid pointing to the class that declared it.
