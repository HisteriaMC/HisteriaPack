# CLAUDE.md

The Bedrock resource pack of **Histeria**, a French PvP Faction server. Bedrock only: anything about Java packs (`pack.mcmeta`,
`assets/`, item models, font providers) does not apply. There is no behavior pack: the server is PocketMine, and what a behavior pack
would declare (items, blocks, entities) is sent by the MiniCore plugin (repo `Histeria`) through CustomiesV2.

Details, to read when the subject comes up:

- `docs/models.md`: held items, armor, mobs, animations, materials, textures and Vibrant Visuals
- `docs/json-ui.md`: the screens of `ui/`, and how the server can drive them

## Publishing: read before any commit

- **`[Publish]` anywhere in the message of the last commit pushed releases the pack to the players**, whatever its case, and from any
  branch without a `/` in its name, not only `main`. Never write it unless the user asks for a release, not even to talk about it.
  A PR merged with it in its title releases too.
- The CI (`.github/workflows/release.yml`) then bumps the version in `manifest.json`, minifies, zips and uploads to the proxy, which
  serves the pack without a restart. It pushes the bump to the branch: pull before going on.
- Never change the version by hand, and never the UUIDs: clients recognise a pack they already have by its UUID and version.
- Everything in the repo goes to the players, except what the `Stage pack for build` step excludes. Add new non-pack files there.
- Without `[Publish]`, a push only stores the work.

## Checking

```bash
tools/check.py                                  # JSON, references, texture sets, lang files
git clone --depth 1 https://github.com/Mojang/bedrock-samples ../bedrock-samples
tools/check.py --vanilla ../bedrock-samples     # also what exists nowhere, needs that clone up to date
```

`main` has old errors, about files nothing uses any more: compare with a run before your change rather than aiming for zero.

The script sees neither the look nor the position of anything. For that a real client is needed: say what is left to look at in game.
On Windows the pack goes in `development_resource_packs`, and Settings > Creator > Content Log shows what the client refused. The client
hides most mistakes otherwise (missing texture in pink and black, invisible entity, vanilla screen instead of ours).

## Where things are, and what they match on the server

The names must be the same on both sides, in lower case. `<name>` is the id without `histeria:`.

| Thing | Here | In MiniCore |
|---|---|---|
| Item icon | `textures/item_texture.json`, key `<name>` | `texturePath` of the item in `items/register/CustomItems.php`: it is at once the id, the icon key and the lang key |
| Item name | `texts/*.lang`: `item.histeria:<name>=` (**no** `.name`) | `ItemRegisteringTrait` |
| Block texture | `textures/terrain_texture.json`; animated: also `textures/flipbook_textures.json` | materials in `blocks/register/CustomBlocks.php`; a plain cube uses the key `<name>` |
| Block model | `models/blocks/*.geo.json` | `LegacyModel`, same file, which also has the collision boxes |
| Block sound | `blocks.json`: `"sound"` | |
| Block name | `texts/*.lang`: `tile.histeria:<name>.name=` (**with** `.name`) | |
| Held model, armor | `attachables/`, by item id | nothing |
| Mob, projectile | `entity/`, by entity id | `registerEntity` in `OneTimeExecute.php`, `getNetworkTypeId()` of the class |
| Sound | `sounds/sound_definitions.json`, `.ogg` in `sounds/` | the key, in a `PlaySoundPacket` |
| Particle | `particles/`, by `identifier` | the identifier, in a `SpawnParticleEffectPacket` |
| Icon in a text | `font/glyph_XX.png` | the character itself, see below |
| Icon of a form button | any texture path, without extension | `imagePaths.yml`, `quests.yml`… |

Renaming a texture that a config of MiniCore names breaks a menu without an error: search for the path in `resources/configs/` of
Histeria first. The configs in production are in `/root/configs`, not in that repo.

**The pack and the plugin are released apart**, and players already online keep the old pack until they join again. Publish the pack
before the server uses something new, and remove from the server before removing from the pack.

### Icons in texts

`font/glyph_E1.png` holds the characters U+E100 to U+E1FF, in a grid of 16 by 16: the third hexadecimal digit is the row, the fourth
the column, from 0. U+E16B is row 6, column 11. The image is square and a multiple of 16 (ours are 256, 512
and 960). A bigger image gives more detail to the icon, not a bigger icon in the text (wiki.bedrock.dev, `text/custom-emojis`).

- `E0` and `E1` also hold the vanilla icons (buttons, controllers): our file replaces the whole page, so never clear a cell without
  knowing what it is. `E8` is ours.
- MiniCore writes the characters directly, with their code in a comment (`//E16B`). Editors show nothing or a square: search by code.

### Lang files

- `fr_FR` and `fr_CA` have the same content, so do `en_US` and `en_UK`: change both of each. The players of other languages get English.
- The code of British English in Bedrock is `en_GB`. `en_UK.lang` matches no language of the game.
- These files only name items and blocks. The messages of the server are in MiniCore (`fra.ini`).

## Adding something

**Item**: a 16×16 PNG in the right folder of `textures/items/`, its key in `item_texture.json`, its texture set (see `docs/models.md`),
its name in the four lang files. Then the item in MiniCore. A held model or an armor also needs its attachables.

**Block**: the same with `textures/blocks/`, `terrain_texture.json`, `blocks.json` for its sound, and a model if it is not a cube.

**Mob**: model, texture, animations and controller, render controller, then `entity/<name>.json` that names them all. Start from
`lycos`, the cleanest one, and copy its files.

## Conventions

- Vanilla files are always there under the pack: refer to `controller.render.item_default`, `geometry.humanoid…` or
  `textures/items/apple` directly, never copy them here.
- What replaces what: textures and sounds by path, and models, animations, controllers, entities and particles by identifier, whole.
  `ui/`, lang files, `item_texture.json`, `terrain_texture.json`, `blocks.json`, `sounds.json` and `sound_definitions.json` are merged
  with the vanilla ones: put only what changes.
- Our identifiers start with `histeria:`; geometry, animations and controllers can't, so they carry the name (`geometry.lycos`,
  `animation.lycos.walk`, `controller.render.lycos`). Without it they replace a vanilla one for the whole game.
- File names in lower case: Windows forgives a wrong case, phones and consoles don't.
- Every kilobyte is downloaded by every player at each release: no source files (`.bbmodel`, `.psd`), sounds in mono OGG.
- One commit per subject. The commented JSON of vanilla is accepted by the game and by the CI.

## References

- https://github.com/Mojang/bedrock-samples: the vanilla pack and Mojang's docs of each version. The reference for any format
- https://wiki.bedrock.dev: community documentation, the only real one for JSON UI
- https://learn.microsoft.com/minecraft/creator: official, for add-ons
