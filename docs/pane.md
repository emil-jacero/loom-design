# The Pane

This document says what the Pane shows, how a card gets into a panel, and how the agents of a workflow shape what is shown. The picture of this part is in [the Pane diagram](../diagrams/components/pane.png), and the picture of the whole system is in [the architecture diagram](../diagrams/platform-architecture.png).

A mock of one view is in [mocks/pane-advisories](../mocks/pane-advisories/). The words are in the [glossary](../GLOSSARY.md). What an artifact is, and what live data is, is in [artifacts](artifacts.md).

## What the Pane shows

The Pane is the screen of the Integration Platform. It shows views.

- **A view** is an arrangement of panels for one purpose. Its layout is an artifact with revisions. Going back to an earlier layout is rarely needed, so the Pane keeps the history of a layout behind a menu.
- **A panel** is a group of cards that one rule chose.
- **A card** shows one revision of an artifact, or live data. A question at a gate is a card too.

## How a card gets into a panel

Only the rule of the panel chooses. A step of a run never places a card.

A step writes an artifact and says what kind it is. A panel whose rule names that kind then shows it. In the case of the security advisories, each run writes one score of an advisory, and the panel "advisories, in order of severity" shows all of them.

Three things follow.

- **A panel always agrees with the engine.** It shows what the engine holds now, and no card can go out of date.
- **Many runs do not change the view.** A hundred runs write a hundred artifacts. The layout of the view stays as it is.
- **A single report needs a rule too.** That rule names the one report.

## What a rule can say

A rule chooses and sorts by three things.

| What | Example |
| --- | --- |
| The kind of the artifact | Scores of advisories |
| Facts about the artifact | Which workflow wrote it, and when |
| Fields that the workflow declares | The severity |

A rule cannot search freely in the content of artifacts. The fields that a workflow declares are a closed set, so a rule can be checked before it is used.

A panel shows the newest revision of each artifact that its rule chooses.

An artifact of a kind with declared fields has a fixed form, so that the engine can read the fields.

## Corrections

When a person corrects a value, the row shows the corrected value, marks it as corrected, and the panel sorts by it. A person who corrects "moderate" to "important" sees the row move up at once.

The artifact itself does not change. The correction is feedback, and the engine keeps it as it was given. Later the feedback improves the workflow, so that the next advisory of that sort is scored right the first time.

Nothing else on the row changes. The other fields still show what the artifact says, and the reason of the person stands under the corrected value.

A gate comes first. While a run waits at a gate about an artifact, its row offers the gate and no correction, so a person speaks in one place.

## Feedback

A person gives feedback on any artifact that a workflow produced.

- **A template names the feedback that its cards take.** The template of the list of advisories names one: a correction of the severity, with a reason. A correction is one sort of feedback, not a second thing beside it.
- **One control on a card.** A card offers the feedback that its template names. When the template names none, the card offers plain feedback: a comment in words.
- **Feedback stays quiet on the screen.** The control is a small icon, not a button with words.
- **Feedback can point to what backs it up.** A person writes it into the message, and the platform finds it there. A pasted link is found as it is. An artifact is named with `#` and its name, or by the link to it.
- **A live card takes no feedback.** Its icon gives feedback on its live data source.

## The Pane framework

The Pane framework is the set of building blocks and rules for views, panels and cards: how they are written, arranged, changed and read. The platform owns it.

The platform offers the Pane framework to the agents of a workflow as tools, the view tools. An agent never writes code that runs on the Pane. People answer gates on the Pane, so what it draws must come from parts that a person has checked.

## Templates

A template is a narrower version of the Pane framework that serves one purpose. An example is "the list of all advisories from the advisory workflow".

- **For a card, a panel or a view.** The template of a panel holds its rule and says how its rows are drawn. It also names the feedback that its cards take.
- **A workflow creates and maintains its templates,** through the view tools.
- **A template is an artifact,** with revisions. A person approves it at a gate before a view can use it.

The platform ships some templates of its own, such as a report, a table and a question.

## What an agent does

| An agent of a workflow | How |
| --- | --- |
| Writes artifacts and says what kind each is | As a step of a run |
| Creates and maintains templates | Through the view tools |
| Arranges the panels of a view | Through the view tools |
| Places a single card in a panel | Never. The rule of the panel chooses. |
| Writes code that runs on the Pane | Never |

## What the Pane asks of the engine

- An artifact has a kind, and a workflow declares the fields of that kind.
- The engine answers a rule: the newest revision of every artifact of a kind, filtered and sorted by facts and by declared fields.
- The engine gives the corrections of a revision together with it.

The full list is in [what the Integration Platform asks of the engine](engine-needs.md).

## Open questions

- **How the view tools are built.** As Dagger tools, or as tools that the platform serves over MCP, the protocol that gives a model tools. MCP is the likely choice. The [Platform service](platform-service.md) would then serve them, and a call to them from a step is an outside call.
- **Who writes the artifact.** When an agent writes a template through a view tool, does the step write the artifact, or does the platform write it for the step?
- **Approval of a later revision.** Does every new revision of a template need the approval of a person, or only the first?
- **Layout and view template.** Is the layout of a view the same thing as the template of a view?
- **The building blocks.** Which building blocks does the Pane framework have? This is a subject on [the list of deep dives](../deep-dives.md#40-the-pane-framework-and-its-templates).
- **How an item leaves a panel.** An advisory that the team has dealt with should leave the list. Does a person write a new revision, or does a later run decide?
- **Order inside one value.** Several advisories have the same severity. A rule needs a second thing to sort by.
- **Which revision a message points to.** When a message names an artifact, does it point to the revision that was newest at that moment?
- **More than one sort of feedback.** Can a template name more than one, and does a card then still show one control?
- **A link in feedback.** An outside link can show something else tomorrow. Does Loom keep a capture of what the link showed when the feedback was given?
- **Who may see what.** May a rule choose artifacts of any workflow in the project, and who may open which view?
