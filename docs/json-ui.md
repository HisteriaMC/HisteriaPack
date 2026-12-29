# JSON UI

The screens of the game, described in `ui/`. Neither Mojang nor Microsoft documents it. This page comes from our files, the vanilla ones
(`resource_pack/ui` of bedrock-samples, 1.26.70) and https://wiki.bedrock.dev/json-ui/json-ui-intro, marked (wiki) when nothing of ours
proves it.

**It is going away.** Mojang is moving screens one by one to Ore UI, which a pack cannot change. Once a screen has moved, our file does
nothing, without an error, and the vanilla file often stays in bedrock-samples. So before working on a screen, have someone check in game
that a visible change in it still shows. Don't start anything big here without telling the user.

There is no version either: an update can break a screen. After a Minecraft update, look at ours in game.

## What we have

| File | Screen | State |
|---|---|---|
| `ui/scoreboards.json` | Scoreboard on the right | Our version of the vanilla elements, with the logo as title |
| `ui/pause_screen.json` | Pause menu | A copy of an old vanilla file with our changes, last touched in August 2025: more than half of its elements are the same as in vanilla |
| `ui/progress_screen.json` | Loading | Also a copy of an old vanilla file, a third of it unchanged |

`textures/ui/*.json` are not screens: they give the borders of the image of the same name (`nineslice_size`, `base_size`).
`textures/ui/scoreboards.json` is a forgotten copy, not read as a screen.

The forms (`ui/server_form.json`), the chests of InvMenu (`ui/chest_screen.json`) and the HUD (`ui/hud_screen.json`) are the vanilla ones.
Never touch `ui/data_driven_container_screen.json`: Mojang asks for it and gives no guarantee on it.

## Basics

```json
{
  "namespace": "pause",

  "quit_button@pause.pause_button_template": {
    "$pressed_button_name": "button.menu_quit",
    "$button_text": "pauseScreen.quit"
  }
}
```

- `name@namespace.other`: a new element that starts as a copy of `other`, and changes what is written.
- Our file is **merged** with the vanilla one of the same path: an element we don't write stays vanilla.
- A new file needs its own `namespace` and a line in `ui/_ui_defs.json`: `{"ui_defs": ["ui/histeria.json"]}`, with only our files.

| `type` | Is |
|---|---|
| `panel` | a box, its children can overlap |
| `stack_panel` | puts its children one after another, `orientation` vertical or horizontal |
| `label`, `image`, `button`, `toggle` | what they say |
| `grid`, `factory` | repeat a template, for lists given by the game |
| `scroll_view`, `input_panel`, `screen`, `custom` | mostly taken from a vanilla template. `custom` draws something of the game (`renderer`) |

### Position and size

- `anchor_from` is a point of the parent, `anchor_to` the point of the element put on it. Both are `center` by default. Give the same value
  to both to stick to a side.
- `offset`: `[x, y]`, y goes down. `layer`: who is in front, relative to the parent.
- `size`: `[width, height]`, each a number of pixels or a text: `"100%"` of the parent, `"100%c"` the sum of the children, `"100%cm"`
  the largest child, `"100%sm"` the largest sibling, `"100%x"` / `"100%y"` its own width or height, `"fill"` what is left in a
  `stack_panel`, `"default"`. They add up: `"100%c + 5px"`.
- A parent in `%c` with a child in `%` of the parent goes round in circles and shows nothing.
- These pixels are those of the GUI scale: test with a phone, not only a wide screen.

### Variables and bindings, not the same thing

| | `$variable` | `#binding` |
|---|---|---|
| Value | fixed when the element is created | followed live |
| From | the file, the parent, `_global_variables.json`, or given by a factory (`$actionbar_text`) | the game, or another element |
| Used in | any property, `variables` + `requires` | `bindings`, then `"text": "#name"` |

`"$size|default": 10` is only a default value: whoever uses the element can give another.

```json
"bindings": [
  { "binding_name": "#hud_title_text_string", "binding_name_override": "#text", "binding_type": "global" },
  {
    "binding_type": "view",
    "source_property_name": "(not (#text = ''))",
    "target_property_name": "#visible"
  }
]
```

- `global`: a value of the game. `collection`: that of a line of a list, with `binding_collection_name`. `view`: computed from other
  bindings, or those of another element with `source_control_name` (`resolve_sibling_scope: true` to look for it next to this one).
- Names of the game can't be made up: look in the vanilla file of that screen.

### Expressions

Always in brackets, texts between `'`: `=`, `<`, `>`, `and`, `or`, `not`, `+`, `-`, `*`, `/`. There is no `!=`, `>=` or `<=`.

- `(#text - 'abc')` removes `abc` from the text. So "contains `abc`" is `(not ((#text - 'abc') = #text))`.
- `('%.6s' * #text)` keeps the first 6 **bytes**: an accent and `§` count for 2, our icons for 3 (wiki). One cut in half disappears.
- `(0 + #text)` makes a number of a text (wiki).

## Changing a vanilla screen

Write **only what changes**. Copying the whole vanilla file, as was done for the pause menu, freezes a version that breaks later.

```json
{
  "namespace": "hud",

  "hud_title_text/title_frame/title": { "shadow": true },

  "root_panel": {
    "modifications": [
      {
        "array_name": "controls",
        "operation": "insert_front",
        "value": [{ "histeria_hud@histeria_hud.main": {} }]
      }
    ]
  }
}
```

- `a/b/c` reaches a child without writing its parents again.
- `modifications` adds to a list or changes it: `insert_back`, `insert_front`, `insert_after`, `insert_before`, `move_*`, `swap`, `replace`,
  `remove`. Writing `controls` or `bindings` directly replaces the **whole** list.
- One entry point per screen, the rest in a file of our own.

## Driving a screen from the server

The server can't send data to a screen of its own. It hides a mark in a text the screen already receives, and the screen shows something
else when it sees it. We do it for the scoreboard: MiniCore names the objective `hist.scoreboard.logo` (`ScoreBoardHandler.php`), and
`ui/scoreboards.json` then hides the title and shows the image:

```json
{ "binding_name": "#objective_sidebar_name", "binding_type": "global" },
{
  "binding_type": "view",
  "source_control_name": "logo",
  "resolve_sibling_scope": true,
  "source_property_name": "(#objective_sidebar_name = 'hist.scoreboard.logo')",
  "target_property_name": "#visible"
}
```

What can carry a mark:

| Sent by the server | Read in the screen |
|---|---|
| Objective of the scoreboard | `#objective_sidebar_name` in `scoreboards.json` |
| Title, subtitle | `#hud_title_text_string`, `#hud_subtitle_text_string` in `hud_screen.json` |
| Action bar | `$actionbar_text`, a variable: only inside `hud_actionbar_text_factory` |
| Title and buttons of a form | `#title_text`; `#form_button_text` and `#form_button_texture` in the collection `form_buttons`, in `server_form.json` |

A player without the pack, or with the old one, sees the mark as it is: publish the pack first, and choose a mark that can be read.
It must not be translated by MiniCore either.

### A form with another look

Not done yet here, method of the wiki (https://wiki.bedrock.dev/json-ui/modifying-server-forms), names checked in the vanilla file:

1. In `ui/server_form.json`, add with `modifications` a second panel to `main_screen_content`, whose `factory` is also named
   `server_form_factory` and whose `control_ids` sends `long_form` to our element.
2. Our element reads `#title_text` and is only visible when the title contains the mark.
3. Add to the vanilla `long_form` the opposite condition, or both show at once.
4. Remove the mark from the title shown: `(#title_text - 'mark')`.

`long_form` is a form with buttons (`SimpleForm`), `custom_form` one with fields (`CustomForm`). Use the vanilla `dynamic_button` for
the buttons: it already handles the click, touch, controller and the images that load.

## Animations

`"alpha": "@histeria_hud.fade"` plays an element that has `anim_type` instead of `type`: `alpha`, `offset`, `size`, `color`, `uv`, `wait`,
`flip_book`, `aseprite_flip_book`; with `from`, `to`, `duration` in seconds, `easing`, and `next` for the one after.

## When it doesn't work

1. Settings > Creator > Content Log. Since 1.26.70 it reports broken JSON UI: unknown elements, anchors or types, impossible sizes,
   invalid expressions, bindings that loop.
2. No error and no change: the screen has moved to Ore UI, the namespace isn't that of the vanilla file, or the new file isn't in
   `_ui_defs.json`.
3. Nothing visible: give a `size` in pixels and a high `layer`, then put back the real values one by one.
4. An empty text: the binding doesn't exist on that screen, or its `binding_type` is wrong.

Many bindings and long expressions cost FPS, above all on the HUD, which is always there.
