# Matplotlib Shortcut — Instructions

This file has been superseded by the updated documentation.

- **User guide:** see [README.md](README.md) for installation, imports, layout, Plot, Scatter, Slider, Dynamic links, Transform, Styles, examples, and troubleshooting.
- **AI coding rules:** see [AGENTS.md](AGENTS.md) for the exact API contract and constraints that coding assistants must follow.

## Important corrections

The current implementation is in mathplotlib_B_API.py.

~~~python
from mathplotlib_B_API import display

d = display(span=10, step=0.05, neg=True, build_en=True)
~~~

Use the constructor parameter **step**, not **acc**. Do not import from **personal_project_API**; that was an old example import. For the current API behavior, always refer to README.md and the source file.
