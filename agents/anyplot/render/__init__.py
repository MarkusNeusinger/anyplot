"""Rendering of adapted code: the contract, runtimes, backends, host gates, PNG hardening and the render store.

No ADK import. The backend is chosen by `AGENT_RENDERER` in `factory.make_backend`; a job's
runtime by its library in `runtimes.runtime_for`. Importing the package loads neither: the
runtimes serve the code checks too, which need no backend and none of its HTTP clients.
"""
