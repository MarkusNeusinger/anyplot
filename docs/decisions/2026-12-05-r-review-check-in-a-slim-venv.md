# impl-review runs the R form check itself, in a slim pinned venv with the checker from the workflow's ref

- Date: 2026-12-05
- Proposed: the R form check needs tree-sitter, and importing it through the package pulls in the whole agent runtime. impl-review could install the `agents` extra (about 900 MB), run the check in a slim pinned venv with the checker's code from main, or leave the static result to impl-generate and only read the staged record, as it does for the smoke run.
- Decided: the slim pinned venv, which keeps the model of the Python check: impl-review computes the static result itself, with code from the workflow's ref, in a small pinned environment like the one it already builds for the readiness scan. He picked it on the decision page without a note.
- Where: #18699
