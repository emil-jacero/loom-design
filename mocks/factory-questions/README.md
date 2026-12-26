# Mock of the Software Factory: three types of question

This mock is older. The design is shown by [the complete mock](../factory-complete/README.md).

How a question reaches a person, and how the model asks it. It belongs to [the Software Factory document](../../docs/software-factory.md), and its fields follow the question blocks of [Plannotator](https://github.com/backnotprop/plannotator). Open `index.html` in a browser. The page is one file and needs nothing else.

All data and numbers are invented, and nothing in the mock is decided.

## What to try

| Try | What it shows |
| --- | --- |
| Read a card from the top | What a person needs to know stands above the question, with a picture or a table that the harness draws. |
| Open "Pros and cons" under a choice | The model may write them. The card keeps them folded. |
| Press "Take the recommendation" | Every card has one button for what the agent recommends or suggests. |
| Type in the free form card | The mock of the client above shows the text as it is typed. |
| Press "I do not understand: ask the thread" and ask something | The agent adds an answer above the question, and the question stays open. |
| Answer the cards, then press the button at the bottom | All answers go to the agent in one batch, as one short message. |
| Look at the right side | The call that the model writes for each card, and what it gets back. |

Words in the address set a view: `?demo` answers the three cards, `?sent` also sends them, `?pc` opens the pros and cons, and `?ask` asks the thread on the first card.

## What the mock does not show

- How the harness and the model make the context of a question. This needs a deep dive.
- A question with a picture for each choice.
- Who gets a question: one person, or a profile.
