"""The `anyplot` agent: the root agent, its tools, the pipeline, the plugins and the `App`.

ADK's loader imports this package as the top-level module `anyplot` (`adk web agents`),
and the service imports it as `agents.anyplot`; both work only because every import
inside the package is relative.

Importing the package loads nothing: a consumer of one part, such as the code checks in
`code/`, does not pay for ADK, the models and the tools. `adk web` looks for `app` in this
package first and then in `anyplot.agent`, where it finds it.
"""
