# Matplotlib Shortcut — Instructions

> Beta v0.1  
> Experimental personal API built on top of Matplotlib.

This project provides a shorter interface for creating dynamic mathematical
visualizations with plots, scatter points, sliders, styling, and coordinate
transformations.

The API is still experimental and may change significantly in future versions.

---

## Basic Setup

```python
import numpy as np
import matplotlib.pyplot as plt

from personal_project_API import display

d1 = display(
    span=10,
    acc=0.001,
    build_en=True
)
````

`span` controls the coordinate range.

`acc` controls the spacing between generated points.

---

## Create Axes

```python
a1 = d1.ax([0, 2], [0, 2])
a2 = d1.ax(0, 2)
a3 = d1.ax(1, 2)
```

Axes use GridSpec positions.

Rows and columns can be integers or lists.

---

## Plot a Function

```python
f = lambda x: x**2

fp = a1.plot(f)
fp.update("x", d1.points)
```

Style can be changed through:

```python
fp.style.set_color("red")
fp.style.set_linestyle("--")
fp.style.set_linewidth(2)
```

---

## Scatter

```python
fs = a1.scatter(f)
fs.update("x", 2)

fs.style.set_sizes([20])
fs.style.set_facecolor("red")
```

A slider can also be used as a dynamic input.

---

## Slider

```python
s1 = a2.slider(
    name="x",
    start=-10,
    stop=10,
    init=0
)
```

Connect it to an object:

```python
fs.update("x", s1)
```

Moving the slider automatically updates objects linked to it.

---

## Dynamic Functions

Functions can receive multiple dynamic inputs.

```python
f = lambda x, a: a * x**2

p = a1.plot(f)

p.update("x", d1.points)
p.update("a", slider)
```

---

## Coordinate Transform

Transform the X coordinate:

```python
a1.transform(
    f,
    slider,
    axis=0
)
```

This performs:

```text
X -> f(X)
```

Transform the Y coordinate:

```python
a1.transform(
    g,
    slider,
    axis=1
)
```

This performs:

```text
Y -> g(Y)
```

The slider interpolates between the original and transformed coordinates.

---

## Cross-Axis Transform

A transformed axis can also depend on another coordinate axis.

Example:

```python
a1.transform(
    lambda y, x: y * f_d(x),
    slider,
    axis=1,
    ref_axis=0
)
```

This performs:

```text
Y -> Y * f'(X)
```

This can be used for local coordinate deformation and derivative
visualizations.

---

## Dark Style

```python
d1.style("dark")
```

Individual object styles can still override the global style.

---

## Build

Always build the display before calling Matplotlib's `show()`:

```python
d1.build()

plt.show()
```

---

## Minimal Example

```python
import numpy as np
import matplotlib.pyplot as plt

from personal_project_API import display

d1 = display(10, 0.001, build_en=True)

graph = d1.ax([0, 2], [0, 2])
control = d1.ax(2, [0, 2])

slider = control.slider(
    name="x",
    start=-10,
    stop=10,
    init=0
)

f = lambda x: np.sin(x)

p = graph.plot(f)
p.update("x", d1.points)
p.style.set_color("red")

s = graph.scatter(f)
s.update("x", slider)
s.style.set_sizes([20])
s.style.set_facecolor("yellow")

d1.style("dark")

d1.build()

plt.show()
```

---

## Status

Current version: **Beta v0.1**

This project was created primarily for experimentation and learning.

The API is not stable yet. Interfaces, class structures, and behavior may
change in future versions.
