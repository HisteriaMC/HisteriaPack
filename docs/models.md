# Models, animations and textures

Checked against the pack and the vanilla samples of 1.26.70. Parts taken from https://wiki.bedrock.dev are marked (wiki).

## How the files hold together

An **attachable** (what a player holds or wears) and a **client entity** (mob, projectile) are built the same way. The file gives short
names to resources, and everything else uses those short names:

```
attachables/beer.json
 ├─ materials   default → entity_alphatest          how it is drawn (transparency, light)
 ├─ textures    default → textures/items/event/…    without extension
 ├─ geometry    default → geometry.beer             models/entity/beer.geo.json
 ├─ animations  hold    → animation.beer.…          animations/, or controller.animation.… of animation_controllers/
 ├─ scripts     animate: which of these play, and when
 └─ render_controllers  → controller.render.…       which geometry, material and texture to draw
```

A short name in `animations` that isn't in `scripts.animate`, nor used by a controller, never plays.

## Held items

Without an attachable the client draws the icon with some thickness. That is enough for most items: `HandEquippedComponent` on the
server already holds it like a tool. To give it a model, `attachables/<name>.json`:

```json
{
  "format_version": "1.10.0",
  "minecraft:attachable": {
    "description": {
      "identifier": "histeria:hang_glider",
      "materials": { "default": "entity_alphatest", "enchanted": "entity_alphatest_glint" },
      "textures": {
        "default": "textures/items/utility/hang_glider",
        "enchanted": "textures/misc/enchanted_item_glint"
      },
      "geometry": { "default": "geometry.hang_glider" },
      "animations": {
        "first_person_hold": "animation.hang_glider.first_person_hold",
        "third_person_hold": "animation.hang_glider.third_person_hold"
      },
      "scripts": {
        "animate": [
          { "first_person_hold": "c.is_first_person" },
          { "third_person_hold": "!c.is_first_person" }
        ]
      },
      "render_controllers": ["controller.render.item_default"]
    }
  }
}
```

- Keep both `enchanted` lines, or an enchanted item loses its glint.
- **The root bone of the model must follow the hand**, with `"binding": "q.item_slot_to_bone_name(c.item_slot)"` and a geometry
  `format_version` of `1.16.0` or more. All our held models do it. Without it the model stays at the feet of the player. Blockbench can
  drop this line when it exports: check it after each export.
- The game shifts a bound bone by 24 on Y (wiki). The odd values of our `*_hold` animations come from it: start from those of a model
  of similar size, not from zero.
- First and third person are two animations. A change to one is to look at in both, and in the left hand if the item goes there.
- To animate a use (drinking, drawing a bow), copy `beer.json` with its animation controller, or `histeria_trident.entity.json`.
  `variable.charge_amount` goes from 0 to 1 with the use.
- The arms of the player are moved by animations of the player, not of the attachable (wiki).
- An attachable with a vanilla id (`bow.json`) replaces that item for everyone.

## Armor

Two files per piece, both needed: `<name>.json` for armor stands and mobs, `<name>.player.json` for players. The second has the
identifier `histeria:<name>.player` and names the item it is for:

```json
"identifier": "histeria:histerite_helmet.player",
"item": { "histeria:histerite_helmet": "query.owner_identifier == 'minecraft:player'" }
```

| Piece | Texture | Geometry (`humanoid` / `player`) | `parent_setup` |
|---|---|---|---|
| Helmet | `<set>_1` | `geometry.humanoid.armor.helmet` / `geometry.player.armor.helmet` | `variable.helmet_layer_visible = 0.0;` |
| Chestplate | `<set>_1` | `….armor.chestplate` | `variable.chest_layer_visible = 0.0;` |
| Leggings | `<set>_2` | `….armor.leggings` | `variable.leg_layer_visible = 0.0;` |
| Boots | `<set>_1` | `….armor.boots` | `variable.boot_layer_visible = 0.0;` |

Textures are 64×32, in `textures/models/armor/`. `parent_setup` hides the second layer of the skin, which would go through the armor.

Our `.player.json` files date from before `animation.armor.<piece>.offset`, which the vanilla ones now play and which moves the armor to
fit the body of the skin. If armor sits badly on some skins, compare with `attachables/diamond_*.player.json` of bedrock-samples.

## Mobs and projectiles

- `entity/<name>.json` with `minecraft:client_entity`. The folder decides what the file is for: new ones never go in `attachables/`,
  where some old projectiles are, two of them (`lumen_ball`, `cleanse_potion`) defined in both folders with a different material.
- With more than two animations use a controller like `lycos.animation_controllers.json`: one state at a time, and `blend_transition`
  smooths the change. With separate conditions in `animate`, animations add up.
- Useful queries: `query.modified_move_speed`, `variable.attack_time` (above 0 during a hit), `query.life_time`,
  `query.is_on_ground`. They only see what the server sends: PocketMine does not send everything a vanilla server does, so look at what
  our mobs already use first.
- The hitbox is the one of the server (`getInitialSizeInfo()`), it does not follow the model.
- A render controller is only needed to choose between textures or parts, or to move the texture. Else `controller.render.default`.

## Animated textures

| On | How |
|---|---|
| A block | frames stacked in one PNG, and `flipbook_textures.json`: `atlas_tile` is the key of `terrain_texture.json` |
| An entity or an attachable | frames stacked, and `uv_anim` in the render controller, see `histerite_tnt`; its material needs `USE_UV_ANIM` |
| An item icon | not possible |
| An image of a screen | `flip_book` or `aseprite_flip_book`, see `json-ui.md` |

## Materials

Use vanilla ones: `entity` (opaque), `entity_alphatest` (holes, both faces drawn), `entity_alphablend` (half transparent),
`entity_emissive_alpha` (parts that glow). `materials/entity.material` only adds variants of `entity` for the moving textures of the TNTs.
Avoid new ones: Mojang no longer supports custom shaders, and a mistake there can crash the client (wiki).

## Textures and Vibrant Visuals

The pack supports Vibrant Visuals (`"capabilities": ["pbr"]`). Each texture of a block, item, entity, model or particle has two files next
to it:

```
chair.png                  the color, the only one used by clients without Vibrant Visuals
chair.texture_set.json     links them
chair_mers.png             the relief of the light
```

```json
{
  "format_version": "1.21.30",
  "minecraft:texture_set": {
    "color": "chair",
    "metalness_emissive_roughness_subsurface": "chair_mers"
  }
}
```

- MERS channels: **red** metal, **green** emits light, **blue** roughness (255 = matt), **alpha** light going through (leaves, wax).
  An ordinary matt surface is `(0, 0, 255, 0)`. A color picker shows that as fully transparent: that's normal.
- **It must stay RGBA with 4 channels**, or the whole set is refused. Many tools drop an alpha channel or turn a small image into a
  palette when saving. The CI compresses these files apart for this reason, `tools/check.py` checks them.
- The names in a set have no folder and no extension: the files must be next to each other, in this pack. A texture that is renamed,
  moved or resized takes its two files along.
- `normal` or `heightmap` can be added for relief, never both.
- Screens (`textures/ui`, `textures/custom_ui`) and `font/` don't need any of this.

Items and blocks are packed in one atlas each. When it is full the client reduces **every** texture in it (wiki): keep 16×16, and 32×32
only when it shows.
