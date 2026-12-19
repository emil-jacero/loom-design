# Mock of the Pane: security advisories

One view on the Pane, for the case of the security advisories. It tests the decisions in [the Pane](../../docs/pane.md) on a real screen. Open `index.html` in a browser. The page is one file and needs nothing else.

All data is invented. The page keeps everything in memory, so a reload brings back the first state.

## What to try

| Try | What it shows |
| --- | --- |
| Press the first icon on a row, pick another severity and give a reason | The row shows the corrected value with your reason under it, is marked as corrected, and moves to its new place at once. The line under it says what the artifact still says. |
| Add an artifact or a link to the reason | Feedback can point to what backs it up. |
| Press the second icon on a row, or the icon in the corner of a card | Feedback in words, on one revision of an artifact. |
| Look at the row of openssl, then answer the question at the top | A gate comes first: the row offers the gate and no correction until the question is answered. |
| Watch "Service health" | A live card. It is fetched again every 20 seconds and is never stored. Its icon gives feedback on the live data source. |
| Change the revision of the report | A card shows one revision of an artifact, and a revision never changes. |
| Press the three dots at the right of the title | The history of the layout. The layout of a view is an artifact, and going back is rarely needed. |
| Press "Design notes" | Hides the notes, to see the screen as a person would. With the notes on, the last note switches between three sets of icons. |

Add `?icons=b` or `?icons=c` to the address to open the page with another set of icons, and `?plain` to open it without the notes.

## What the mock does not show

- How an item leaves the list. That is an open question in the Pane document.
- How a person is told that a gate is open.
- Sign-in, and who may see what.
- The other parts of the screen: runs, artifacts and automations.
