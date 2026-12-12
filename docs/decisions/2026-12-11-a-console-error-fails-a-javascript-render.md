# A console error fails a JavaScript smoke render

- Date: 2026-12-11
- Proposed: the render harness exits 0 whenever nothing throws and the mount node is not empty, so a chart that draws only axes because its values turned into `NaN` passed. The harness already logs every console error. Rendering all 1,617 JavaScript catalogue files unmodified, every one exited 0 and exactly one logged console errors, itself a broken file. The options: a console error fails the render, the same plus a render in the chat's sandbox mode, or exit code and canvas only.
- Decided: a smoke render passes only when the harness exits 0, the image is on the canvas, and no console error was logged. He picked the recommended option on the decision page without a note.
- Where: #19892
