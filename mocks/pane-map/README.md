# Mock of the Pane: the Map

Four views on the Map, for a world with invented data. It tests the design in [the Map](../../docs/map.md) on a real screen, and wears the [Design System](../../design-system/). Open `index.html` in a browser. The page is one file and needs nothing else.

It is Monday, 09:30, in the world `example`. The three questions that the document walks through get the same answers here. The page keeps everything in memory, so a reload brings back the first state.

## What to try

| Try | What it shows |
| --- | --- |
| Open "An area" | What hangs on the short name `forge`. A dashed box is where the area ends, because others share the thing. |
| Press a box, or a name in the list | All that the Map holds about one thing: its fields, where each fact is from, and what changed on it. "Empty", "Not reported" and "Not read" are three different answers. |
| Pick "Friday, 18:00" | The same question about an earlier time. The volume of the forge was smaller then. |
| In "A way", pick `print-2` | An empty answer. It says "None was seen" and not "There is none", because a part of the world could not be looked at. |
| Press "The query" | The query behind the view. Change it and press "Ask", or take one of the examples. |
| Take "A slip in a name" | A kind that nobody declared is refused, and the refusal names what is near. |
| In "What changed", open the app `survey` | Six things that went are one line, because they hang together. |
| Open the server `build-7` | It was not there on Friday and is not there now. It shows because every look between is read. |
| In "What is doubted", press "They are gone" | Only a person or a later look ends a doubt. After that, "What changed" lists the buckets as gone. It can be taken back. |
| Press "Look now" | The collectors look, and the facts are new. The site `lab` still does not answer. |
| Press "You" | The four themes, light and dark. |

`#area`, `#way`, `#changed` and `#doubted` open a view. `?mode=light` and `?mode=dark` set the light, and `?theme=` one of the four themes.

## What the mock does not show

- The answer to other queries than its own examples. For those it only checks the names, in a simple way.
- The helper "what can be asked", and the copy.
- A card of the Map in a view with other cards, such as an artifact beside it.
- How a short name and a text of the Handbook are written. That belongs to the Handbook.
- Sign-in, and more than one world.
