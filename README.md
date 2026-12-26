# Matplotlib Shortcut

A small object-oriented wrapper around Matplotlib for building multi-Axes mathematical visualizations with interactive sliders, linked data, coordinate transformations, and reusable styles.

> **API status:** Experimental. This guide documents the implementation in this repository. The Python source file is the source of truth; this README does not promise features that are not implemented.

## Contents

- [What it provides](#what-it-provides)
- [Installation and import](#installation-and-import)
- [Quick start](#quick-start)
- [Build workflow](#build-workflow)
- [Display and layout](#display-and-layout)
- [Plot](#plot)
- [Scatter](#scatter)
- [Slider](#slider)
- [Dynamic data links](#dynamic-data-links)
- [Coordinate transformations](#coordinate-transformations)
- [Styles](#styles)
- [Complete example](#complete-example)
- [Limitations and troubleshooting](#limitations-and-troubleshooting)

## What it provides

| Object | Purpose |
|---|---|
| display | Owns the coordinate samples, Axes layout, GridSpec, and Figure build process. |
| Axes object (created by display.ax) | Represents one cell or span of cells in the layout. |
| Plot object (created by ax.plot) | Draws a line graph, coordinate grid, or supplied line segments. |
| Scatter object (created by ax.scatter) | Draws a dynamic pointer or static 2D point grid. |
| Slider object (created by ax.slider) | Wraps a Matplotlib Slider and notifies linked objects when its value changes. |
| Array object (created by d.array) | Generates a reactive NumPy ndarray from named inputs and notifies dependent objects. |
| Dynamic system | Supplies named values to Array, Plot, and Scatter functions. |
| Transform system | Applies slider-controlled coordinate changes to Plot and Scatter objects in an Axes. |
| Style system | Applies dark/light presets and object-specific Matplotlib methods. |

The central idea is: **declare the complete figure first, then call display.build() once.**

## Installation and import

Clone the repository and enter its directory:

~~~bash
git clone https://github.com/workinghqbao/matplotlib-shortcut.git
cd matplotlib-shortcut
~~~

Create/activate a virtual environment if needed, then install the runtime dependencies:

~~~bash
python -m pip install numpy matplotlib rich
~~~

The implementation file in this repository is named **mathplotlib_B_API.py** (the spelling is intentional in the current filename). When running a Python script from the repository root, import the API with:

~~~python
from mathplotlib_B_API import display
~~~

There is no packaging metadata in the repository yet, so this README does not claim that the project can currently be installed with pip as a package.

## Quick start

This example draws a sine curve. A slider controls its amplitude.

~~~python
import numpy as np
import matplotlib.pyplot as plt

from mathplotlib_B_API import display

# Coordinate samples: -10.0 up to (but excluding) 10.0.
d = display(span=10, step=0.05, neg=True)

# Use one Axes for the graph and a separate row for the slider.
ax_graph = d.ax(0, 0)
ax_control = d.ax(1, 0)

amplitude = ax_control.slider(
    name="Amplitude",
    start=0,
    stop=3,
    init=1,
    step_res=1,
    axis=0,
)

curve = ax_graph.plot(
    func=lambda x, a: a * np.sin(x),
    kind="line-graph",
    points=d.points,
)
curve.update("x", curve.points)
curve.update("a", amplitude)

d.style("dark")
ax_graph.style.set_title("Interactive sine wave")
ax_graph.style.set_xlabel("x")
ax_graph.style.set_ylabel("y")
curve.style.set_linewidth(2)

fig = d.build()
plt.show()
~~~

Move the Slider to recalculate and redraw the linked line graph.

## Build workflow

Use this order:

1. Create the display with display(span, step, neg=True, build_en=True).
2. Create every Axes with d.ax(row, col).
3. Add Plot, Scatter, and Slider objects to their Axes.
4. Create reactive Arrays with d.array(func), then register their inputs.
5. Register Plot/Scatter input values with .update(...).
6. Register coordinate transformations with ax.transform(...), if needed.
7. Configure preset and custom styles.
8. Call d.build() once.
9. Display with plt.show() or save the returned Figure with fig.savefig(...).

Create the objects and register their links before build(). Slider callbacks are connected during the build process. The display must contain at least one Axes before build() is called.

## Display and layout

### Constructor

~~~python
d = display(span, step, neg=True, build_en=True)
~~~

| Parameter | Meaning |
|---|---|
| span | Positive endpoint used to construct the coordinate range. |
| step | Spacing passed to numpy.arange. |
| neg=True | Generate points from -span up to, but not including, span. |
| neg=False | Generate points from 0 up to, but not including, span. |
| build_en=True | Allow build() to create and return a Figure. With False, build() does not create a Figure. |

The coordinate array is constructed as:

~~~python
np.arange(-span if neg else 0, span, step)
~~~

The resulting array is available as d.points. The upper endpoint is excluded.

### Creating Axes

~~~python
ax = d.ax(row, col)
~~~

Each row/col argument may be an integer or a two-item [start, stop] span. The stop index is exclusive, like a Python slice.

~~~python
ax_left = d.ax(0, 0)
ax_right = d.ax(0, 1)
ax_wide = d.ax([1, 2], [0, 2])  # Rows 1:2, columns 0:2.
~~~

The number of GridSpec rows and columns is inferred from the largest indices used by the Axes. A span of [0, 2] occupies indices 0 and 1.

### Slider layout rules

The GridSpec manager changes the dimensions of whole rows/columns to make room for Sliders:

- A horizontal Slider (axis=0) makes its GridSpec row thin.
- A vertical Slider (axis=1) makes its GridSpec column thin.
- Put horizontal Sliders in dedicated rows and vertical Sliders in dedicated columns.
- An Axes containing Slider(s) cannot also contain Plot or Scatter objects.
- All Sliders in the same Axes must use the same orientation.
- Avoid placing a graph in another Axes that shares a row/column made thin for a Slider.

## Array

Create a reactive Array with:

~~~
samples = d.array(func=sample_range)
samples.update({
    "value": limit_slider,
    "delta": sample_delta,
})
~~~

The function is called with keyword arguments whose names match the keys
registered through .update(). Its result is converted with numpy.asarray and
exposed as `samples.points`. The Array object itself can be passed to another
Dynamic object; the resolver reads its `.points` value.

### Example: Slider-controlled sampling

~~~python
def sample_range(value, delta):
    lower_bound = -d.span if d.neg else 0
    tolerance = abs(d.step) * 1e-9

    if not np.isfinite(delta) or delta <= 0:
        raise ValueError("delta must be a positive finite number.")

    stride = max(
        1,
        int(np.floor(delta / abs(d.step) + 0.5))
    )

    mask = (
        (d.points >= lower_bound - tolerance)
        & (d.points <= value + tolerance)
    )

    return d.points[mask][::stride]

samples = d.array(func=sample_range)
samples.update({
    "value": limit_slider,
    "delta": sample_delta,
})

curve = ax_graph.plot(
    func=lambda x, a: a * np.cos(x),
    points=samples,
)
curve.update("a", amplitude_slider)
~~~

Here, `delta` is the requested distance between adjacent samples. The
function converts it to an integer stride using:

~~~
stride = max(1, nearest_integer(delta / abs(d.step)))
~~~

The actual spacing is `stride * abs(d.step)`, because the source samples
come from `d.points`. A requested spacing that is not an exact multiple of
`d.step` is rounded to the nearest available spacing. For example, with
`d.step = 0.05`, a requested `delta = 0.93` produces a stride of 19 and
an actual spacing of 0.95. Values smaller than `abs(d.step)` use a stride
of 1.

When `d.build()` runs, Arrays are evaluated before Plot and Scatter objects.
If one Array depends on another Array, the dependency is evaluated first.
Circular Array dependencies raise a ValueError when the links are registered
or when the Arrays are built.

After build, changing a linked Slider recalculates the Array, replaces its
`.points` ndarray, and notifies its dependents. A line graph created with
`points=samples` uses the Array both as its X input and its rendered X
coordinates, so its X and Y data are recalculated together even when the
number of samples changes.

You can also link an Array explicitly:

~~~python
curve.update("x", samples)
~~~

Use `samples.points` when you need the current raw NumPy array. Before the
first build, the Array has not yet been evaluated and `.points` is `None`.

## Plot

Method:

~~~python
ax.plot(func=None, kind="line-graph", resolution=10, coordinate=None, points=None)
~~~

The implementation supports exactly three Plot kinds.

### Line graph

A line graph pairs the Plot's own `points` array with the Y values returned by `func`. If `points` is omitted, it defaults to `d.points`. Every function argument must be supplied through `.update()`. This lets several line graphs in one Display use different sampling densities.

~~~python
curve = ax.plot(
    func=lambda x, scale: scale * np.sin(x),
    kind="line-graph",
    points=d.points,          # This Plot uses the Display's full sampling.
)
curve.update("x", curve.points)
curve.update("scale", 2.0)
~~~

Use vectorized NumPy functions: when x is an array, `func` should return a compatible array of Y values. The X input passed to `update("x", ...)` must have the same length as the Plot's `points` array.

### Independent sampling per Plot

Each line-graph Plot can use its own sampling array without changing the parent Display or other Plots:

~~~python
points_400 = d.points
points_100 = d.points[::4]

fine_curve = ax.plot(
    func=lambda x: np.sin(x),
    points=points_400,
)
coarse_curve = ax.plot(
    func=lambda x: np.cos(x),
    points=points_100,
)

fine_curve.update("x", fine_curve.points)
coarse_curve.update("x", coarse_curve.points)
~~~

Both curves share the same Display and Axes, but use different numbers of samples. When a linked Slider changes, each line graph recalculates using its own X samples. The Plot's `points` property is the sampling array used to form its rendered X coordinates.

### Change a Plot's sampling while the program runs

Use `.set_points(new_points)` to replace one line graph's sampling array. If the Plot has an input named `x`, it is synchronized automatically. If the Plot is already built, the line is recalculated and redrawn immediately.

~~~python
# A Slider controls the upper endpoint of this Plot's sample range.
limit = control_ax.slider(
    name="t",
    start=0,
    stop=10,
    init=1,
)

def samples_from_zero_to(value):
    return d.points[
        (d.points >= 0) & (d.points <= value)
    ]

curve = ax.plot(
    func=lambda x: np.sin(x),
    points=samples_from_zero_to(limit.val),
)
curve.update("x", curve.points)

def update_sampling(value):
    curve.set_points(samples_from_zero_to(value))

limit.on_changed(update_sampling)
~~~

The initial sampling is set from `limit.val` before build, so the first render already shows the correct interval. When the user moves the Slider, `on_changed` receives the new value and `set_points` updates only this Plot. Other Plots and `d.points` remain unchanged.

### Grid

Grid creates vertical and horizontal LineCollection segments from d.points:

~~~python
grid = ax.plot(kind="grid", resolution=10)
~~~

The implementation samples points with points[::resolution - 1]. Use an integer resolution of at least 2; resolution=1 produces a zero slice step and fails.

### Separated lines

Separated draws caller-supplied line segments:

~~~python
segments = [
    [[0, 0], [1, 1]],
    [[1, 0], [0, 1]],
    [[2, 0], [2, 2]],
]

lines = ax.plot(
    kind="separated",
    coordinate=segments,
)
~~~

coordinate must follow Matplotlib LineCollection segment format: a sequence of line segments, each containing coordinate pairs.

## Scatter

Method:

~~~python
ax.scatter(func=None, kind="pointer", resolution=10)
~~~

The implementation supports exactly two Scatter kinds.

### Pointer

Pointer evaluates func and combines its output with the linked input named x. The x key is required because the implementation reads it directly.

~~~python
point = ax.scatter(
    func=lambda x, offset: np.sin(x) + offset,
    kind="pointer",
)
point.update("x", 1.0)
point.update("offset", 0.25)
~~~

x may be a scalar or array. The implementation converts it to at least a one-dimensional array before creating scatter coordinates.

### Space

Space creates a static 2D point grid from the display coordinate samples:

~~~python
points = ax.scatter(kind="space", resolution=10)
~~~

Like Grid, this mode samples points with a slice step of resolution - 1. Use an integer resolution of at least 2. Space does not recalculate its source coordinates from Dynamic inputs.

## Slider

Method:

~~~python
slider = ax.slider(
    name,
    start,
    stop,
    init,
    step_res=1,
    axis=0,
)
~~~

| Parameter | Meaning |
|---|---|
| name | Label shown beside the Slider. |
| start | Minimum value. |
| stop | Maximum value. |
| init | Initial value. |
| step_res | Integer multiplier for the display step; must be at least 1. |
| axis=0 | Horizontal orientation. |
| axis=1 | Vertical orientation. |

The actual Slider step is:

~~~python
slider_step = step_res * d.step
~~~

Read the current value with `slider.val`. Before build(), it returns `init`; after build(), it returns the current Matplotlib Slider value.

### Register a Slider callback

Use `.on_changed(callback)` to run a function whenever the Slider moves. The callback receives the new Slider value.

~~~python
def report_value(value):
    print("New value:", value)

slider.on_changed(report_value)
~~~

Callbacks can be registered before or after `d.build()`. A callback registered before build is connected when the underlying Matplotlib Slider is created.

## Dynamic data links

Array, Plot, and Scatter objects inherit the Dynamic interface. Arrays
produce ndarray values; Plot and Scatter use those values as function inputs.

### Link one value

~~~python
curve.update("x", d.points)
curve.update("scale", slider)
~~~

### Link several values

~~~python
curve.update({
    "x": d.points,
    "scale": slider,
})
~~~

For each linked object, the Dynamic resolver chooses its value in this order:

1. object.points, if the object has a points attribute;
2. otherwise object.val, if the object has a val attribute;
3. otherwise the object itself.

The function is called with keyword arguments:

~~~python
result = curve.func(**curve._get_value)
~~~

Therefore, the names passed to update() must match the parameter names in func.

### How Slider callbacks work

When a Slider object is linked to a Plot or Scatter, the Slider registers that object as a callback target. During build(), the Slider connects its on_changed event to the linked object's _update() method. The linked Plot/Pointer is then recalculated when the Slider moves.

Both update(name, value) and update(mapping) replace existing values.
When a reactive source is replaced or no longer used by any input key, the
object's subscription is updated so the old source no longer triggers it.

## Coordinate transformations

Method:

~~~python
ax.transform(func, control, axis, ref_axis=None)
~~~

| Parameter | Meaning |
|---|---|
| func | Coordinate transformation function. |
| control | Slider-like control object. |
| axis=0 | Transform the X coordinate. |
| axis=1 | Transform the Y coordinate. |
| ref_axis=None | Transform only the selected coordinate. |
| ref_axis=0 or 1 | Also pass the reference coordinate to func. |

### Single-axis transform

~~~python
# Blend the X coordinate toward x**2.
ax.transform(
    func=lambda x: x**2,
    control=blend_slider,
    axis=0,
)
~~~

When ref_axis is None, func receives the original selected coordinate.

### Cross-axis transform

~~~python
# Transform Y as a function of both Y and X.
ax.transform(
    func=lambda y, x: y + x**2,
    control=blend_slider,
    axis=1,
    ref_axis=0,
)
~~~

When ref_axis is set, func receives two positional arguments in this order: (old_selected_coordinate, reference_coordinate).

### Interpolation

The control value is used as the blend ratio:

~~~python
new_coordinate = old * (1 - ratio) + transformed * ratio
~~~

- ratio = 0: original coordinate.
- ratio = 1: fully transformed coordinate.
- 0 < ratio < 1: interpolation between original and transformed coordinate.
- Values outside 0..1 extrapolate rather than clamp.

Transforms are applied in the order in which they are registered. They affect the coordinates used for rendering; they do not overwrite the Plot/Scatter source data.

## Styles

Two presets are available:

- dark
- light

Set a preset on the display or on an individual object:

~~~python
d.style("dark")
ax.style("light")
~~~

Preset inheritance flows from Display to Axes to child Plot/Scatter/Slider objects. A child preset overrides its inherited preset.

### Custom Matplotlib styling

The style property records method calls to be applied to the underlying Matplotlib object during build():

~~~python
ax.style.set_title("My graph")
ax.style.set_xlabel("x")
ax.style.set_ylabel("y")

curve.style.set_linewidth(2)
curve.style.set_alpha(0.8)

points.style.set_sizes([40])
points.style.set_facecolor("red")
~~~

The custom method must exist on the target Matplotlib object:

- Axes object: Matplotlib Axes methods.
- Plot object: LineCollection methods.
- Scatter object: PathCollection methods.
- Slider object: Matplotlib Slider methods.

Preset commands run before custom commands, so custom styling can override preset styling. Custom commands are local to the object; they do not inherit from parent objects.

Do not use custom .style.set_...() calls on the display itself in the current implementation. Presets such as d.style("dark") are supported, but custom commands are applied to the object's build attribute, and display.build is a method rather than the Figure.

## Complete example

This example combines a dynamic line, a dynamic pointer, an amplitude Slider, a separate transform-blend Slider, styling, and a Y-coordinate transform.

~~~python
import numpy as np
import matplotlib.pyplot as plt

from mathplotlib_B_API import display

d = display(span=10, step=0.05, neg=True)

ax_graph = d.ax(0, 0)
ax_amplitude = d.ax(1, 0)
ax_blend = d.ax(2, 0)

amplitude = ax_amplitude.slider(
    name="Amplitude",
    start=0,
    stop=3,
    init=1,
    step_res=1,
    axis=0,
)

blend = ax_blend.slider(
    name="Transform blend",
    start=0,
    stop=1,
    init=0,
    step_res=1,
    axis=0,
)

curve = ax_graph.plot(
    func=lambda x, a: a * np.sin(x),
    kind="line-graph",
)
curve.update({"x": d.points, "a": amplitude})

marker = ax_graph.scatter(
    func=lambda x, a: a * np.sin(x),
    kind="pointer",
)
marker.update({"x": 1.0, "a": amplitude})

ax_graph.transform(
    func=lambda y: y**2,
    control=blend,
    axis=1,
)

d.style("dark")
ax_graph.style.set_title("Matplotlib Shortcut")
ax_graph.style.set_xlabel("x")
ax_graph.style.set_ylabel("y")
curve.style.set_linewidth(2)
marker.style.set_sizes([45])

fig = d.build()
plt.show()

# Optional: save the built figure.
# fig.savefig("example.png", dpi=150, bbox_inches="tight")
~~~

## Limitations and troubleshooting

These are current implementation constraints, not general Matplotlib restrictions:

- Supported Plot kinds are exactly line-graph, grid, and separated.
- Supported Scatter kinds are exactly pointer and space.
- Grid, Separated, and Scatter Space do not recalculate their source coordinates from Dynamic inputs.
- Line Graph and Pointer require a function and all of that function's named inputs to be registered before build().
- A line-graph Array supplied through `points=` is automatically linked as the function's `x` input.
- Pointer requires a linked input named x.
- Array functions must return data convertible by `numpy.asarray`; their named inputs must be registered before build().
- Circular dependencies between Array objects are rejected during build().
- A Slider Axes cannot also contain Plot or Scatter objects.
- All Sliders in one Axes must share the same orientation.
- A horizontal Slider makes its whole GridSpec row thin; a vertical Slider makes its whole GridSpec column thin.
- Use integer resolution >= 2 for Grid and Space.
- Both update(name, value) and update(mapping) replace existing keys and keep reactive subscriptions synchronized.
- At least one Axes must exist before build().
- build_en=False prevents build() from creating a Figure.
- Style proxies are bound to their owning objects while sharing the Display's style tree.

| Symptom | Check |
|---|---|
| Missing function argument / TypeError | Register every function parameter with update(); names must match exactly. |
| KeyError for x in Pointer | Register the required x input: pointer.update("x", value). |
| Slider moves but a graph does not update | Link the Slider or Array before build(); check the function names. |
| Array has no output before build | Call d.build() once; Arrays are evaluated as part of the build workflow. |
| Line graph has mismatched X and Y lengths | Ensure the function returns one Y value for each current X sample. |
| Error about Slider and Plot/Scatter sharing an Axes | Move the Slider to its own Axes. |
| Error about mixed Slider orientations | Use the same axis value for all Sliders in that Axes. |
| Grid/Space invalid slice step | Use integer resolution >= 2. |
| Custom style method fails | Check that the underlying Matplotlib object has that method. |
| ImportError | Run from the repository root and import from mathplotlib_B_API. |

## Related files

- [AI coding rules](AGENTS.md)
- [Legacy instructions](Instruction.md)
- [Example directory](examples/)
- [Dynamic sampling with delta](examples/dynamic_sampling.py)

Run the example from the repository root:

~~~bash
python -m examples.dynamic_sampling
~~~
