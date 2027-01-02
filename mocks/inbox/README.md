# Mock of the Inbox

One screen where a person sees what the agents of Loom ask and tell. It shows the design in [Messages](../../docs/messages.md). Open `index.html` in a browser. The page is one file, needs nothing else and loads nothing from the network. Its look comes from the [Design System](../../design-system/), of which it holds a copy.

All data is invented. The page keeps everything in memory, so a reload brings back the first state. The dark bar at the top is no part of Loom.

## What to try

| Try | What it shows |
| --- | --- |
| Pick an answer, write a note, and press "Send 1 answer" | The answers of all threads go out together. The thread changes from "Blocked by you" to "Waits for you", because its second question has time. |
| Press "Accept recommendation" | A quick answer: it picks what the agent recommends, and sends this one card at once. A recommendation is optional, and a question without one has no such button. |
| Press "I changed my mind" on the card that you sent, and answer anew | What was sent is never changed. The old answer holds until the newer one is sent, and both stay. |
| Write a question into the field, and press "Ask back" | What you had picked there is taken back. The card waits for the agent and is not counted. Its thread says "Waits for an agent" when nothing else is open there. After a moment the explanation stands on the card. |
| Open "Show when a bike is ready", and only write "yes" | Words alone are no leave. It needs a pick, for one of three lengths. |
| Look at the frame of that card | A leave, a review, a merge and a command ask for a permission. Each has a violet frame and a band that says so. |
| Open "A calendar for the laundry room", and press "Compare them in large" | Pictures stand beside each other, and open in large. One can pick there too. The arrow keys go from one to the next, and Escape closes it. |
| Go back to "Show when a bike is ready", and press "Skip" with a note | The note goes along, and the card says that this is not a yes. |
| Open "Print a label for each bike" | A merge has a press of its own and acts at once. "Not yet" can be changed later. |
| Open "The weekly order of parts", and write something | A review without words has only "Approve". With words it has "Give feedback" and "Approve with feedback". An automation asks here, so its workflow says what "Skip" means. Once it is answered its run goes on, and the card is not answered again. |
| Open "Swap a booking with a neighbour" | A command, which runs on a connected computer or by hand. And a secret: its value is saved at once, and the page forgets it. It also forgets a value that was not saved, when one leaves the thread. |
| Open "For you" | News, notes with their three choices, and a thread that stands still because of something outside. This mode has no number. |
| On a phone | The list fills the screen, and a press opens one thread. |

![The Inbox on a phone](pictures/phone.png)

## Addresses

The part after `#` names the place: `#needs`, `#for`, `#needs/bike` for a thread, and `#for/n2` for one piece of news.

## What the mock does not show

- The page where a person reads a plan or a change and comments on it. The guided review is a [subject of its own](../../deep-dives.md#18-the-guided-review).
- The whole thread, and the other parts of Loom that the navigation names. Which entries stand there is not designed.
- A request that turns from "Waits for you" into "Blocked by you", and the notification that the person then gets.
- What happens when a part fails.
