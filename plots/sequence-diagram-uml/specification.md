# sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)

## Description

A sequence diagram shows how several participants work through one task together. Every participant has a vertical dashed lifeline under a name box, the messages between them are horizontal arrows in time order from top to bottom, and slim activation bars show who is busy at each step. Software engineers, API authors and system designers use it to document one run of a process, because it shows who calls whom, in which order, and who waits for an answer. The notation comes from the Unified Modeling Language (UML).

## Applications

- Documenting how the services of a web application handle one request, such as a login or an order
- Explaining a protocol step by step, for example a card payment between terminal, shop and bank
- Agreeing how devices work together, such as the key, control unit and door locks of a car
- Describing who informs whom in a clinic when a ward orders a lab test

## Data

- `step` (integer) - position of the message in time, for example 3; steps run 1, 2, 3 … without gaps
- `sender` (string) - the participant the arrow starts at, for example `Order service`
- `receiver` (string) - the participant the arrow ends at, for example `Stock`, or the same name as `sender` for a self call
- `message` (string) - the short text on the arrow, for example `reserve items`
- `kind` (categorical) - `call` (the sender waits for the answer), `async` (the sender carries on) or `reply`; a self call has kind `call`
- `reply_to` (integer, optional) - for a reply, the step of the call it answers; empty on every other row
- Size: 4 to 6 participants and 10 to 15 messages, one row per message, with all three kinds and at least one self call
- Example, for the format only (a version tells a process of its own and not this online purchase with the names changed; the same pattern of calls and replies is fine): an online order with six participants, written as `step,sender,receiver,message,kind,reply_to`: `1,App,Order service,place order,call,`; `2,Order service,Order service,check cart,call,`; `3,Order service,Stock,reserve items,call,`; `4,Stock,Order service,items reserved,reply,3`; `5,Order service,Payment,charge card,call,`; `6,Payment,Bank,authorize amount,call,`; `7,Bank,Payment,approved,reply,6`; `8,Payment,Order service,payment done,reply,5`; `9,Order service,Stock,commit reservation,call,`; `10,Stock,Order service,committed,reply,9`; `11,Order service,Mail service,send confirmation,async,`; `12,Order service,App,order confirmed,reply,1`

## Notes

- Each participant's name stands in a box at the top of its dashed lifeline; a copy of the box at the foot of the lifeline is allowed and not required. Participants are ordered from left to right as they first appear in the messages, the sender before the receiver, and the lifelines are evenly spaced and run from the box to below the last step
- Every message has its own height, and the steps are evenly spaced, because they show order and not duration. There is no time axis: no axes, ticks, tick labels or grid, and no axis titles
- A call is a solid line with a filled arrowhead, an asynchronous message a solid line with an open arrowhead (two strokes, not a filled triangle), and a reply a dashed line with an open arrowhead. A small key names the three with a short sample of each line and arrowhead; it sits outside the lifelines, for example in a corner beside the last participant or below the diagram
- The data is nested like a call stack: a reply answers the most recent call that is still open. Every call except a self call has exactly one reply, which runs from its receiver back to its sender. The receiver's activation bar begins where the call arrives and ends where this reply leaves
- The receiver of an asynchronous message has a short bar that begins where the message arrives and ends before the next step, and it sends nothing because of that message. The participant that starts the run may go without a bar; if it has one, it runs from step 1 to the last step it takes part in
- Arrows touch the edge of a bar or, where no bar runs, the lifeline at both ends: an arrow leaves the outer edge of the sender's innermost running bar and ends at the facing edge of the receiver's bar, so no arrowhead is hidden under a bar. An arrow between participants that are not neighbors is drawn over the lifelines and any bars in between, not broken at them
- A self call is a small rectangular loop that leaves the running bar on its right edge, runs to the right, down and back, and ends with a filled arrowhead slightly lower on the right edge of a second, nested bar; this second bar begins at the arrow's tip or, better, slightly above it, so the head meets its side, and ends before the next step. A self call has no reply
- A bar that starts while another bar of the same participant is still running, as after a self call, is offset to the right by about half a bar width and drawn on top with a thin edge in the page color or the ink, so both levels stay visible
- Every message text is horizontal and in readable words, directly above its own arrow and not longer than it, or to the right of its loop, where it stays far enough from the next message's text that the two don't read as one label; a step number in front of the text ("3: reserve items") is allowed and not required. Where the text crosses a lifeline, the lifeline is interrupted behind the text by a patch in the page color. No text lies on an activation bar or a name box, and the first text keeps a clear gap to every name box; space the lifelines so the longest text between neighbors fits
- The messages tell one believable process: no step contradicts an earlier one, and the last reply fits what the run has done. A call asks for something its sender waits for, even if the answer takes long; an asynchronous message tells its receiver something it can act on without answering
- Where messages or bars have hover text, it appears one at a time, for the message or bar under the pointer
- Color belongs to the activation bars, either the first Imprint color (brand green) for all bars or one Imprint color per participant in canonical order, which its name box repeats as a fill or a border. Lifelines, arrows, arrowheads and message texts use the theme's ink, and the kind of message is told by line style and arrowhead alone
- The diagram shows one run from start to end. Frames for alternatives and loops, and marks for creation and destruction, are not part of this plot type
- Check values: a correct implementation counts these from its own data, never hard-coded. (1) There is one bar for every row that is not a reply, not counting a bar for the participant that starts the run; the example's five calls with their replies, one self call and one asynchronous message give 12 arrows and 7 activation bars (https://en.wikipedia.org/wiki/Sequence_diagram). (2) The bar of an inner call lies within the time span of the bar of the call that caused it: in the example, the Bank bar (steps 6 to 7) lies within the Payment bar (steps 5 to 8), which lies within the Order service bar (steps 1 to 12)
- Differs from the existing `network-directed` spec, whose nodes have free positions and no order in time, and from `gantt-dependencies`, where the length of a bar is a duration on a date axis
- Reference: https://en.wikipedia.org/wiki/Sequence_diagram and https://developer.ibm.com/articles/the-sequence-diagram/

## What a good version looks like

- A good version shows: one name box per participant above an evenly spaced dashed lifeline, ordered by first appearance, and one horizontal arrow per message, or a small loop for a self call, at evenly spaced heights in step order.
- A good version shows: calls as solid lines with filled arrowheads, asynchronous messages as solid lines with open arrowheads and replies as dashed lines with open arrowheads, all in one ink, named by a small key.
- A good version shows: an activation bar from each call's arrival to its reply's departure, a short bar for the receiver of the asynchronous message and for each self call, inner bars within the span of their callers, and a nested bar offset to the right.
- A good version shows: every arrow ending at the edge of a bar or lifeline with its arrowhead fully visible, and each message text horizontal above its own arrow or beside its loop, never on a bar.
- Expected, not a defect: no axes, ticks or axis titles, long arrows passing over the lifelines between their ends, empty stretches of lifeline between bars, and a starting participant without a bar.
- A good version shows: where a message text crosses a lifeline, the lifeline is interrupted behind the text so the words stay readable.
