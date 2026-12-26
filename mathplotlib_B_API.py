import numpy as np
import math as m
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider
from matplotlib.gridspec import GridSpec
from matplotlib.collections import LineCollection
from rich import print
import copy

class _dynamic:
    """Shared named-input and dependency system for reactive objects."""

    def __init__(self):
        self.link_dict = {}

    @staticmethod
    def _linked_sources(mapping):
        """Return unique reactive sources referenced by a link mapping."""
        sources = []
        for obj in mapping.values():
            if callable(getattr(obj, "_import", None)):
                if not any(obj is source for source in sources):
                    sources.append(obj)
        return sources

    def _sync_sources(self, previous_sources):
        """Keep subscriptions aligned with the current link mapping."""
        current_sources = self._linked_sources(self.link_dict)

        for source in previous_sources:
            if not any(source is current for current in current_sources):
                unimport = getattr(source, "_unimport", None)
                if callable(unimport):
                    unimport(self)

        for source in current_sources:
            if not any(source is previous for previous in previous_sources):
                source._import(self)

    def update(self, *args):
        """Register or replace named inputs for this object's function.

        Supported forms
        ---------------
        update(name, value)
            Register or replace one input. The name must match a parameter
            in the object's function.

        update(mapping)
            Register or replace several inputs at once.

        Values are resolved in this order:
        1. Use `.points` when the supplied object has that attribute.
        2. Otherwise use `.val` when the object has that attribute.
        3. Otherwise pass the supplied value itself.

        Reactive sources such as Sliders and Array objects automatically
        register this object as a dependent. Replacing a link also updates
        the subscription.

        Examples
        --------
        curve.update("x", d.points)
        curve.update("amplitude", amplitude_slider)
        curve.update({"x": d.points, "amplitude": amplitude_slider})
        """
        previous_sources = self._linked_sources(self.link_dict)

        if len(args) == 2:
            name, obj = args
            if not isinstance(name, str):
                raise ValueError(
                    f"value {name} is not str, type of name is {type(name)}"
                )
            self.link_dict[name] = obj

        elif len(args) == 1:
            data = args[0]
            if not isinstance(data, dict):
                raise ValueError(
                    f"data is not dict, type of data is {type(data)}"
                )
            if not all(isinstance(name, str) for name in data):
                raise ValueError("All input names must be strings.")
            self.link_dict.update(data)

        else:
            raise ValueError(
                f"update() accepts 1 or 2 arguments, got {len(args)}."
            )

        self._sync_sources(previous_sources)
        return self

    def _cal(self, _=None):
        self.y = self.func(**self._get_value)

    @property
    def _get_value(self):
        return {
            name:
                obj.points if hasattr(obj, "points")
                else obj.val if hasattr(obj, "val")
                else obj
            for name, obj in self.link_dict.items()
        }


class _transform:
    """Internal slider-controlled coordinate transformation.

    A transform changes one coordinate column of Plot and Scatter data.
    Its control value is used as a linear blend between the original and
    transformed coordinates.
    """

    def __init__(self, ax, func, control, axis, ref_axis=None):
        self.ax = ax
        self.func = func
        self.control = control
        self.axis = axis
        self.ref_axis = ref_axis

        self.control._import(self)

    def apply(self, coor):
        """Return a copy of coordinates with this transformation applied.

        Parameters
        ----------
        coor : array-like
            Coordinate array whose final dimension contains X and Y.

        Returns
        -------
        numpy.ndarray
            Transformed copy. The original coordinate array is unchanged.
        """
        coor = coor.copy()

        # coordinate đang bị bóp
        old = coor[..., self.axis]

        # transform bình thường:
        # X -> f(X)
        # hoặc Y -> f(Y)
        if self.ref_axis is None:
            new = self.func(old)

        # cross-axis transform:
        # ví dụ Y -> func(Y, X)
        else:
            ref = coor[..., self.ref_axis]
            new = self.func(old, ref)

        ratio = self.control.val

        coor[..., self.axis] = (
            old * (1 - ratio)
            + new * ratio
        )

        return coor

    def _update(self, _=None):
        self.ax._update_transform()

PRESETS = {
    "dark": {
        "display": {
            "facecolor": "#1e1e1e",
            "margin": 0.06,
            "wspace": 0.25,
            "hspace": 0.4,
        },

        "_ax": {
            "facecolor": "#1e1e1e",
            "foreground": "#d8d8d8",
            "aspect": 1,
        },

        "_plot": {
            "color": "#d8d8d8",
        },

        "_scatter": {
            "color": "#d8d8d8",
        },

        "_slider": {
            "facecolor": "#1e1e1e",
            "track_color": "#555555",
            "active_color": "#aaaaaa",
            "text_color": "#d8d8d8",

            # 1/100 của chiều NGẮN GridSpec cell
            "ratio": 0.05,
        },
    },

    "light": {
        "display": {
            "facecolor": "white",
            "margin": 0.06,
            "wspace": 0.25,
            "hspace": 0.4,
        },

        "_ax": {
            "facecolor": "white",
            "foreground": "#222222",
            "aspect": 1,
        },

        "_plot": {
            "color": "#222222",
        },

        "_scatter": {
            "color": "#222222",
        },

        "_slider": {
            "facecolor": "white",
            "track_color": "#dddddd",
            "active_color": "#555555",
            "text_color": "#222222",
            "ratio": 0.05,
        },
    }
}


class _style:
    """Shared style manager for preset inheritance and custom Matplotlib calls.

    Presets are `"dark"` and `"light"`. Custom calls such as
    `.style.set_title(...)` are recorded and applied during `display.build()`.
    Presets inherit from display to Axes to child objects; custom calls do not.
    """

    def __init__(self, owner=None, style_dict=None):
        self.style_dict = {} if style_dict is None else style_dict
        self.owner = owner

    # .style("dark")
    def __call__(self, style=None):
        """Set a named style preset for the object owning this style proxy.

        Parameters
        ----------
        style : {"dark", "light"} or None
            Preset to apply. If omitted, return the style proxy so that a
            custom Matplotlib method can be chained.

        Returns
        -------
        _style
            The style proxy bound to this object.

        Examples
        --------
        d.style("dark")
        ax.style("light")
        """
        if style is not None:

            if style not in PRESETS:
                raise ValueError(
                    f'Unknown style preset "{style}"'
                )

            self.style_dict.setdefault(
                self.owner,
                {
                    "preset": None,
                    "commands": []
                }
            )

            self.style_dict[self.owner]["preset"] = style

        return self

    # .style.set_xxx(...)
    def __getattr__(self, name):
        """Create a deferred call to a method on the underlying Matplotlib object.

        Attribute names are treated as Matplotlib method names. For example,
        `ax.style.set_title("Graph")` is deferred until `d.build()`, then
        calls `Axes.set_title("Graph")`. The method must exist on the
        underlying object (Axes, LineCollection, PathCollection, or Slider).

        Custom commands belong only to the object on which `.style` was
        accessed; they are not inherited from a parent object.
        """

        def save(*args, **kwargs):

            self.style_dict.setdefault(
                self.owner,
                {
                    "preset": None,
                    "commands": []
                }
            )

            self.style_dict[self.owner]["commands"].append(
                (name, args, kwargs)
            )

            return self

        return save


    # --------------------------------------------------
    # TREE
    # preset inherit
    # custom command KHÔNG inherit
    # --------------------------------------------------

    def _tree(self, root):

        def walk(obj, inherited_preset=None):

            own = self.style_dict.get(obj)

            preset = inherited_preset

            if own is not None:
                if own["preset"] is not None:
                    preset = own["preset"]

            node = {
                "preset": preset,

                # command chỉ thuộc object này
                "commands":
                    own["commands"]
                    if own is not None
                    else [],

                "children": {}
            }

            # display -> axes
            if hasattr(obj, "axes"):

                for child in obj.axes:
                    node["children"][child] = walk(
                        child,
                        preset
                    )

            # ax -> plot/scatter/slider
            elif hasattr(obj, "obj"):

                for group in obj.obj.values():

                    for child in group:
                        node["children"][child] = walk(
                            child,
                            preset
                        )

            return node

        return {
            root: walk(root)
        }


    # --------------------------------------------------
    # PRESET
    # --------------------------------------------------

    def _apply_preset(self, obj, preset):

        if preset is None:
            return

        config = PRESETS[preset].get(
            type(obj).__name__
        )

        if config is None:
            return


        # =========================
        # DISPLAY
        # =========================

        if type(obj).__name__ == "display":

            obj.fig.set_facecolor(
                config["facecolor"]
            )

            margin = config["margin"]

            obj.fig.subplots_adjust(
                left=margin,
                right=1 - margin,
                bottom=margin,
                top=1 - margin,
                wspace=config["wspace"],
                hspace=config["hspace"],
            )


        # =========================
        # AX
        # =========================

        elif type(obj).__name__ == "_ax":

            ax = obj.build

            ax.set_facecolor(
                config["facecolor"]
            )

            # Graph axes are 1:1. Slider axes keep automatic aspect,
            # otherwise set_aspect(1) would fight the GridSpec 100:1 ratio.
            if not obj.obj["slider"]:
                ax.set_aspect(
                    config["aspect"],
                    adjustable="datalim"
                )

            foreground = config["foreground"]

            ax.grid()

            ax.tick_params(
                colors=foreground
            )

            ax.xaxis.label.set_color(
                foreground
            )

            ax.yaxis.label.set_color(
                foreground
            )

            ax.title.set_color(
                foreground
            )

            for spine in ax.spines.values():
                spine.set_color(
                    foreground
                )

            if obj.obj["slider"]:
                ax.set_axis_off()


        # =========================
        # PLOT
        # =========================

        elif type(obj).__name__ == "_plot":

            if hasattr(obj, "build"):
                obj.build.set_color(
                    config["color"]
                )


        # =========================
        # SCATTER
        # =========================

        elif type(obj).__name__ == "_scatter":

            if hasattr(obj, "build"):
                obj.build.set_color(
                    config["color"]
                )


        # =========================
        # SLIDER
        # =========================

        elif type(obj).__name__ == "_slider":

            if not hasattr(obj, "build"):
                return

            slider = obj.build

            obj.artist.set_facecolor(
                config["facecolor"]
            )

            # track
            if hasattr(slider, "track"):
                slider.track.set_facecolor(
                    config["track_color"]
                )

            # active part
            if hasattr(slider, "poly"):
                slider.poly.set_facecolor(
                    config["active_color"]
                )

            # label
            slider.label.set_color(
                config["text_color"]
            )

            # current value text
            slider.valtext.set_color(
                config["text_color"]
            )


    # --------------------------------------------------
    # CUSTOM MATPLOTLIB COMMAND
    # --------------------------------------------------

    def _apply_commands(self, obj, commands):

        if not commands:
            return

        # mặc định command đánh vào build
        target = getattr(
            obj,
            "build",
            None
        )

        if target is None:
            return

        for name, args, kwargs in commands:

            method = getattr(
                target,
                name
            )

            method(
                *args,
                **kwargs
            )


    # --------------------------------------------------
    # BUILD STYLE TREE
    # --------------------------------------------------

    def _build(self, root):

        tree = self._tree(root)

        def walk(obj, node):

            # preset trước
            self._apply_preset(
                obj,
                node["preset"]
            )

            # custom sau -> override preset
            self._apply_commands(
                obj,
                node["commands"]
            )

            # rồi mới xuống con
            for child, child_node in node["children"].items():

                walk(
                    child,
                    child_node
                )

        walk(
            root,
            tree[root]
        )

style_manager = _style()


class _stylable:
    """Mixin that exposes the deferred `.style` configuration interface."""

    @property
    def style(self):
        """Return a style proxy bound specifically to this object.

        Preset and custom style commands are stored in the shared style tree,
        while each proxy retains its own owner. This avoids owner mix-ups
        when style proxies are stored or used across multiple objects.
        """
        return _style(owner=self, style_dict=style_manager.style_dict)

        


class display(_stylable):
    """Create and manage a Matplotlib figure with a GridSpec-based layout.

    The display owns a shared one-dimensional coordinate array in
    `display.points`. Create reactive Arrays with `.array()`, create Axes
    with `.ax()`, add Plot/Scatter/Slider objects, configure links and
    styles, and finally call `.build()`.

    Parameters
    ----------
    span : float
        Positive endpoint used to construct the coordinate range.
    step : float
        Spacing between coordinate samples.
    neg : bool, default=True
        If True, points range from `-span` to `span` (upper endpoint
        excluded). If False, points range from 0 to `span`.
    build_en : bool, default=True
        If False, `.build()` does not create a Figure.

    Examples
    --------
    d = display(span=10, step=0.05)
    ax = d.ax(0, 0)
    curve = ax.plot(lambda x: np.sin(x))
    curve.update("x", d.points)
    fig = d.build()
    plt.show()
    """

    points: np.ndarray
    """One-dimensional coordinate samples shared by Axes in this display."""

    def __init__(self, span, step, neg=True, build_en=True):
        """Initialize the display and generate its shared coordinate samples.

        See the class documentation for parameter descriptions.
        """
        self.span = span
        self.step = step
        self.neg = neg
        self.build_en = build_en

        self.points = np.arange(
            -span if neg else 0,
            span,
            step
        )

        self.axes = []
        self.arrays = []

    class _array(_dynamic):
        """Reactive NumPy array generated from named Dynamic inputs.

        Instances are created with `display.array(func=None)`. Use
        `.sample_range()` for Display-based sampling, or pass a custom
        function and link its inputs with `.update()`. Slider or Array
        changes automatically recalculate `.points` and notify dependents.
        """

        def __init__(self, display, func=None):
            super().__init__()
            if func is not None and not callable(func):
                raise TypeError("func must be callable or None.")

            self.display = display
            self.func = func
            self.points = None
            self.update_list = []

        def _import(self, value):
            """Register a dependent object once."""
            if not any(value is current for current in self.update_list):
                self.update_list.append(value)

        def _unimport(self, value):
            """Remove a dependent object when its last link is replaced."""
            self.update_list = [
                current for current in self.update_list
                if current is not value
            ]

        def _depends_on(self, target, visited=None):
            """Return True when this Array depends directly or indirectly on target."""
            if self is target:
                return True
            if visited is None:
                visited = set()
            if self in visited:
                return False
            visited.add(self)

            for source in self.link_dict.values():
                if (
                    isinstance(source, display._array)
                    and source._depends_on(target, visited)
                ):
                    return True
            return False

        def update(self, *args):
            """Register inputs while rejecting circular Array dependencies."""
            if len(args) == 2:
                proposed = dict(self.link_dict)
                proposed[args[0]] = args[1]
            elif len(args) == 1 and isinstance(args[0], dict):
                proposed = dict(self.link_dict)
                proposed.update(args[0])
            else:
                # Let the shared Dynamic implementation report argument errors.
                return super().update(*args)

            for source in proposed.values():
                if (
                    isinstance(source, display._array)
                    and source._depends_on(self)
                ):
                    raise ValueError(
                        "Circular dependency detected between Array objects."
                    )

            return super().update(*args)

        def sample_range(self, value, delta):
            """Configure this Array to sample Display points over a range.

            Parameters
            ----------
            value : float or Slider
                Upper sampling limit. The lower limit is the Display's
                lower bound: -display.span when neg=True, otherwise zero.
            delta : float or Slider
                Requested distance between adjacent samples. The value is
                converted to the nearest integer stride of display.step.

            Returns
            -------
            _array
                This Array object, allowing method chaining.

            Examples
            --------
            points = d.array().sample_range(
                value=limit_slider,
                delta=spacing_slider,
            )
            """
            self.func = self._sample_range
            self.update({
                "value": value,
                "delta": delta,
            })
            return self

        def _sample_range(self, value, delta):
            """Return Display samples using the requested physical spacing."""
            step = abs(self.display.step)

            if not np.isscalar(delta) or not np.isfinite(delta) or delta <= 0:
                raise ValueError("delta must be a positive finite number.")

            if step == 0:
                raise ValueError("display.step must be non-zero.")

            lower_bound = -self.display.span if self.display.neg else 0
            tolerance = step * 1e-9

            stride = max(
                1,
                int(np.floor(delta / step + 0.5))
            )

            mask = (
                (self.display.points >= lower_bound - tolerance) &
                (self.display.points <= value + tolerance)
            )

            return self.display.points[mask][::stride]

        def _calculate(self):
            if self.func is None:
                raise RuntimeError(
                    "This Array has no function. Pass func=... to d.array() "
                    "or configure it with .sample_range(...) before build()."
                )

            # Preserve the original exception if the user's function itself
            # raises TypeError; it may be unrelated to missing Dynamic inputs.
            result = self.func(**self._get_value)
            self.points = np.asarray(result)
            return self.points

        def _build(self, visiting=None, built=None):
            """Evaluate dependencies before this Array's initial value."""
            if visiting is None:
                visiting = set()
            if built is None:
                built = set()

            if self in built:
                return
            if self in visiting:
                raise ValueError(
                    "Circular dependency detected between Array objects."
                )

            visiting.add(self)

            for source in self.link_dict.values():
                if isinstance(source, display._array):
                    source._build(visiting, built)

            self._calculate()
            visiting.remove(self)
            built.add(self)

        def _update(self, _=None):
            """Recalculate this Array and notify all dependent objects."""
            self._calculate()

            for value in tuple(self.update_list):
                value._update()

    class _ax(_stylable):
        """One plotting area positioned within the parent display's GridSpec.

        Create this object through `display.ax(row, col)`; do not instantiate
        it directly. Add Plot, Scatter, Slider, or coordinate transforms
        through its public methods.
        """

        def __init__(self, display, row, col):
            self.display = display
            self.row = row
            self.col = col
            self.points = self.display.points
            self.obj = {
                "plot":[],
                "scatter":[],
                "slider":[]
            }
            self.transforms = []

        def _build(self,fig_gs):
            self.fig = fig_gs[0]
            self.gs = fig_gs[1]

            self.build = self.fig.add_subplot(
                self.gs[
                    self.row[0] if isinstance(self.row,list) else self.row:
                    self.row[1] if isinstance(self.row,list) else self.row + 1
                    ,
                    self.col[0] if isinstance(self.col,list) else self.col:
                    self.col[1] if isinstance(self.col,list) else self.col + 1
                    ]
            )

            for plot in self.obj["plot"]:
                plot._build(self.build)

            for scatter in self.obj["scatter"]:
                scatter._build(self.build)

            for slider in self.obj["slider"]:
                slider._build(self.build)

            return self.build

        def transform(
            self,
            func,
            control,
            axis,
            ref_axis=None):
            """Register a slider-controlled transformation for this Axes.

            Parameters
            ----------
            func : callable
                Coordinate transformation. With no `ref_axis`, it receives
                the original selected coordinate. With `ref_axis`, it
                receives two positional arguments:
                `(old_selected_coordinate, reference_coordinate)`.
            control : Slider
                Slider-like object whose `.val` is the blend ratio.
            axis : {0, 1}
                Coordinate to transform: 0 for X, 1 for Y.
            ref_axis : {0, 1} or None, default=None
                Optional other coordinate supplied to `func`. When omitted,
                the transformation depends only on the selected coordinate.

            Returns
            -------
            _transform
                The registered transformation object.

            Notes
            -----
            The output coordinate is blended as
            `old * (1 - control.val) + func_output * control.val`.
            A control range of 0..1 gives interpolation from original to
            fully transformed coordinates. The transform is applied to Plot
            and Scatter coordinates in this Axes when they are rendered.

            Examples
            --------
            # Move X toward x**2 as the Slider moves from 0 to 1.
            ax.transform(lambda x: x**2, blend_slider, axis=0)

            # Change Y using both Y and X.
            ax.transform(
                lambda y, x: y + x**2,
                blend_slider,
                axis=1,
                ref_axis=0,
            )
            """
            transform = _transform(
                self,
                func,
                control,
                axis,
                ref_axis
            )

            self.transforms.append(transform)

            return transform

        def _apply_transform(self, coor):
            for transform in self.transforms:
                coor = transform.apply(coor)

            return coor

        def _update_transform(self):
            for plot in self.obj["plot"]:
                plot._render()

            for scatter in self.obj["scatter"]:
                scatter._render()

        class _plot(_dynamic, _stylable):
            """Plot object backed by a Matplotlib LineCollection.

            Instances are returned by `ax.plot()`. Supported kinds are
            `"line-graph"`, `"grid"`, and `"separated"`.
            """

            def __init__(
                self,
                ax,
                func=None,
                kind="line-graph",
                resolution=10,
                coordinate=None,
                points=None,
            ):
                """Initialize a Plot and its sampling coordinates.

                Parameters
                ----------
                ax : _ax
                    Parent Axes wrapper.
                func : callable or None, default=None
                    Function evaluated for a line graph. Inputs are supplied
                    by calling `.update()` on the returned Plot.
                kind : {"line-graph", "grid", "separated"}, default="line-graph"
                    Plot type to build.
                resolution : int, default=10
                    Sampling factor used by Grid.
                coordinate : array-like or None, default=None
                    Explicit line segments used by Separated.
                points : array-like, reactive Array, or None, default=None
                    X-coordinate samples used only by this line graph.
                    If omitted, this Plot uses the parent Display's points.
                    A reactive Array is automatically linked as the function's
                    `x` input and as the rendered X-coordinate source. For a
                    static array, register the function input with
                    `.update("x", points)` when needed.

                Notes
                -----
                The sampling array is independent for each Plot. Changing
                this Plot's points does not modify display.points or the
                sampling arrays of other Plot objects.
                """
                super().__init__()

                self.ax = ax
                self.kind = kind
                self.func = func
                self.y = None

                self.coordinate = coordinate
                self.resolution = resolution

                if isinstance(points, display._array):
                    # A reactive Array supplies the function's x input and
                    # the X coordinates used to render this Line Graph.
                    self.points = np.asarray(ax.display.points)
                    self.update("x", points)
                else:
                    self.points = np.asarray(
                        ax.display.points if points is None else points
                    )

            def _get_x_points(self):
                """Resolve the current X samples, including a linked Array."""
                if "x" in self.link_dict:
                    x_points = np.asarray(self._get_value["x"])
                    if x_points.ndim != 1:
                        raise ValueError(
                            "Line-graph X samples must be a one-dimensional array."
                        )
                    self.points = x_points
                    return x_points

                return self.points

            def _calculate_coordinate(self):
                """Recalculate Y and pair it with the current X samples."""
                self._cal()

                x_points = np.asarray(self._get_x_points())
                y_points = np.asarray(self.y)

                if x_points.ndim != 1:
                    raise ValueError(
                        "Line-graph X samples must be a one-dimensional array."
                    )
                if y_points.ndim != 1:
                    raise ValueError(
                        "Line-graph func must return a one-dimensional Y array."
                    )
                if len(x_points) != len(y_points):
                    raise ValueError(
                        "Line-graph X and Y arrays must have the same length; "
                        f"got {len(x_points)} and {len(y_points)}."
                    )

                return np.column_stack((x_points, y_points))

            def _build(self,artist):

                self.artist = artist

                if self.kind == "separated":
                    self.build = LineCollection(segments=self.coordinate)

                elif self.kind == "line-graph":
                    self.coordinate = self._calculate_coordinate()
                    self.build = LineCollection(segments=[self.coordinate])


                elif self.kind == "grid":
                    grid = self.ax.display.points[::self.resolution - 1]
                    points = self.ax.display.points
                                        
                    self.vertical = np.stack(
                        np.meshgrid(grid, points, indexing="ij"),
                        axis=-1
                    )

                    self.horizontal = self.vertical[..., ::-1]

                    self.coordinate = np.concatenate((self.vertical, self.horizontal))

                    self.build = LineCollection(
                        (self.coordinate)
                    )

                    self.build.set_linewidth(1)

                else:
                    raise ValueError(
                        f"""plot kind "{self.kind}" is undefind. kind variable only has "separated", "line-graph", "grid"."""
                        )
                    
                self.artist.add_collection(self.build)

            def set_points(self, points):
                """Replace this line graph's sampling array and redraw it.

                Parameters
                ----------
                points : array-like
                    One-dimensional X-coordinate samples for this Plot.

                Returns
                -------
                _plot
                    This Plot object, allowing method chaining.

                Notes
                -----
                If this Plot has a Dynamic input named "x", that input is
                updated automatically. If the Plot has already been built,
                its Y values are recalculated and the rendered line is
                refreshed immediately. This method is intended for
                kind="line-graph".

                Examples
                --------
                # Keep only Display samples between zero and the Slider value.
                def update_range(value):
                    samples = d.points[
                        (d.points >= 0) & (d.points <= value)
                    ]
                    curve.set_points(samples)
                """
                if self.kind != "line-graph":
                    raise ValueError(
                        "set_points() is only supported for kind='line-graph'."
                    )

                new_points = np.asarray(points)
                if new_points.ndim != 1:
                    raise ValueError(
                        "Plot points must be a one-dimensional array."
                    )

                self.points = new_points

                # Keep the function's X input synchronized with the rendered X.
                if "x" in self.link_dict:
                    self.update("x", self.points)

                # Before build(), _build() will calculate and render using
                # the latest points. After build(), update immediately.
                if hasattr(self, "build"):
                    self._update()

                return self

            def _update(self, _=None):
                if self.kind == "line-graph":
                    self.coordinate = self._calculate_coordinate()

                    if hasattr(self, "build"):
                        self._render()
                
            def _get_coor(self):
                return self.coordinate

            def _set_coor(self, coor):
                if self.kind == "line-graph":
                    self.build.set_segments([coor])

                elif self.kind in ("grid", "separated"):
                    self.build.set_segments(coor)

            def _render(self):
                coor = self.ax._apply_transform(
                    self.coordinate
                )

                self._set_coor(coor)
        
        def plot(
            self,
            func=None,
            kind="line-graph",
            resolution=10,
            coordinate=None,
            points=None,
        ):
            """Create a Plot object inside this Axes.

            Parameters
            ----------
            func : callable or None, default=None
                Function used by `kind="line-graph"`. Its keyword parameters
                must be registered with the returned object's `.update()`.
                For a line graph, X is the Plot's own `points` array.
                The function result supplies Y. If `points` is omitted,
                it defaults to `display.points`.
            kind : {"line-graph", "grid", "separated"}, default="line-graph"
                `"line-graph"` evaluates `func` and draws a continuous
                LineCollection; `"grid"` draws horizontal and vertical
                coordinate lines; `"separated"` draws supplied line segments.
            resolution : int, default=10
                Sampling factor used by Grid. The implementation uses
                `display.points[::resolution - 1]`; use an integer >= 2.
                It is not a separate sampling interval for line-graph.
            coordinate : array-like or None, default=None
                Line segments for `kind="separated"`, formatted as a
                sequence of segments, each containing coordinate pairs.
            points : array-like, reactive Array, or None, default=None
                Independent X-coordinate samples for this line graph.
                Defaults to `display.points`. A reactive Array is
                automatically linked as the function's `x` input and the
                rendered X-coordinate source. For static arrays, register
                the function's X input explicitly with
                `.update("x", plot.points)`.

            Returns
            -------
            _plot
                Plot object. Use `.update()` to link function inputs and
                `.style` to configure its LineCollection.

            Examples
            --------
            curve = ax.plot(lambda x, a: a * np.sin(x))
            curve.update("x", curve.points)
            curve.update("a", amplitude_slider)

            # Different sampling densities in the same Display:
            dense = ax.plot(
                lambda x: np.sin(x),
                points=d.points,          # e.g. 400 samples
            )
            coarse = ax.plot(
                lambda x: np.cos(x),
                points=d.points[::4],     # e.g. 100 samples
            )
            dense.update("x", dense.points)
            coarse.update("x", coarse.points)

            grid = ax.plot(kind="grid", resolution=10)

            segments = [[[0, 0], [1, 1]], [[1, 0], [0, 1]]]
            lines = ax.plot(kind="separated", coordinate=segments)
            """
            plot = self._plot(
                self, func, kind, resolution, coordinate, points
            )
            self.obj["plot"].append(plot)
            return plot

        class _scatter(_dynamic, _stylable):
            """Scatter object backed by a Matplotlib PathCollection.

            Instances are returned by `ax.scatter()`. Supported kinds are
            `"pointer"` and `"space"`.
            """

            def __init__(self, ax, func=None, kind="pointer", resolution=10):

                super().__init__()

                self.ax = ax
                self.kind = kind
                self.func = func
                self.resolution = resolution

                self.y = None

            def _build(self,artist):
                self.artist = artist

                if self.kind == "pointer":

                    self._cal()

                    x = self._get_value["x"]

                    self.coordinate = np.column_stack((
                        np.atleast_1d(x),
                        np.atleast_1d(self.y)
                    ))

                    self.build = self.artist.scatter(
                        self.coordinate[:, 0],
                        self.coordinate[:, 1]
                    )

                elif self.kind == "space":

                    grid = self.ax.display.points[::self.resolution - 1]

                    X,Y = np.meshgrid(grid, grid)
                    self.coordinate = np.column_stack((X.ravel(),Y.ravel()))

                    self.build = self.artist.scatter(
                        self.coordinate[:,0],
                        self.coordinate[:,1]
                    )

                    self.build.set_sizes(1)

                else:
                    raise ValueError(
                        f"""scatter kind "{self.kind}" is undefined. kind variable only has "pointer", "space"."""
                        )

            def _update(self, _=None):
                if self.kind == "pointer":
                    self._cal()

                    x = self._get_value["x"]

                    self.coordinate = np.column_stack((
                        np.atleast_1d(x),
                        np.atleast_1d(self.y)
                    ))

                    self._render()

            def _get_coor(self):
                return self.coordinate

            def _set_coor(self, coor):
                self.build.set_offsets(coor)

            def _render(self):
                coor = self.ax._apply_transform(
                    self.coordinate
                )

                self._set_coor(coor)

        def scatter(self, func=None, kind="pointer", resolution=10):
            """Create a Scatter object inside this Axes.

            Parameters
            ----------
            func : callable or None, default=None
                Function used by `kind="pointer"`. Register all function
                inputs using the returned object's `.update()`. Pointer
                requires an input named `x`, which supplies its X position;
                the function result supplies Y.
            kind : {"pointer", "space"}, default="pointer"
                `"pointer"` draws one or more dynamic points.
                `"space"` draws a static 2D grid of points made from the
                display's coordinate samples.
            resolution : int, default=10
                Sampling factor used by Space. The implementation uses
                `display.points[::resolution - 1]`; use an integer >= 2.

            Returns
            -------
            _scatter
                Scatter object. Use `.update()` to link Pointer inputs and
                `.style` to configure the PathCollection.

            Examples
            --------
            marker = ax.scatter(lambda x, a: a * np.sin(x))
            marker.update("x", slider)
            marker.update("a", amplitude)

            point_grid = ax.scatter(kind="space", resolution=10)
            """
            scatter = self._scatter(self, func, kind, resolution)
            self.obj["scatter"].append(scatter)
            return scatter

        class _slider(_stylable):
            """Slider wrapper used to control Dynamic objects and transforms.

            Instances are returned by `ax.slider()`. A Slider can be linked
            to Plot/Pointer objects through `.update()`, or used as the
            control argument of `ax.transform()`.
            """

            def __init__(self, ax, name, start, stop, init, step_res=1, axis=0):
                """Store Slider configuration; the Matplotlib Slider is made in build()."""
                self.ax = ax
                self.name = name
                self.start = start
                self.stop = stop
                if step_res < 1:
                    raise ValueError(f"step_res value ({step_res}) is less than 1")
                if isinstance(step_res,int) is False:
                    raise ValueError(f"step_res type: {type(step_res)} is not int")
                self.step = step_res*self.ax.display.step
                self.init = init
                self.axis = axis

                self.update_list = []
                self.callbacks = []

            def _import(self, value):
                """Register a dependent object once."""
                if not any(value is current for current in self.update_list):
                    self.update_list.append(value)

            def _unimport(self, value):
                """Remove a dependent object when its last link is replaced."""
                self.update_list = [
                    current for current in self.update_list
                    if current is not value
                ]

            def on_changed(self, callback):
                """Register a callback to run whenever this Slider changes.

                Parameters
                ----------
                callback : callable
                    Function called with the new Slider value as its only
                    positional argument.

                Returns
                -------
                callable or int
                    Before build(), returns the callback function after
                    storing it for later connection. After build(), returns
                    Matplotlib's callback connection ID.

                Notes
                -----
                Register callbacks before or after display.build(). A
                callback registered before build() is connected when the
                Matplotlib Slider is created.

                Examples
                --------
                def update_sampling(value):
                    samples = d.points[
                        (d.points >= 0) & (d.points <= value)
                    ]
                    curve.set_points(samples)

                limit_slider.on_changed(update_sampling)
                """
                if not callable(callback):
                    raise TypeError("callback must be callable.")

                if hasattr(self, "build"):
                    return self.build.on_changed(callback)

                self.callbacks.append(callback)
                return callback

            def _build(self, artist):
                # GridSpec already allocated this Axes.
                self.artist = artist

                if self.axis not in (0, 1):
                    raise ValueError(
                        f"slider axis must be 0 or 1, got {self.axis}"
                    )

                self.build = Slider(
                    ax=self.artist,
                    label=self.name,
                    valmin=self.start,
                    valmax=self.stop,
                    valinit=self.init,
                    valstep=self.step,
                    orientation=(
                        "horizontal" if self.axis == 0 else "vertical"
                    )
                )

                for value in self.update_list:
                    self.build.on_changed(value._update)

                for callback in self.callbacks:
                    self.build.on_changed(callback)

            @property
            def val(self):
                """Current Slider value; before build(), this is the initial value."""
                if hasattr(self, "build"):
                    return self.build.val
                return self.init

        def slider(self, name, start, stop, init, step_res=1, axis=0):
            """Create a Slider in this Axes.

            Parameters
            ----------
            name : str
                Label displayed next to the Slider.
            start, stop : float
                Minimum and maximum Slider values.
            init : float
                Initial Slider value.
            step_res : int, default=1
                Integer multiplier of the parent display's step. The actual
                step is `step_res * display.step`; must be an integer >= 1.
            axis : {0, 1}, default=0
                Orientation: 0 for horizontal, 1 for vertical.

            Returns
            -------
            _slider
                Slider wrapper. Read its current value with `.val`.

            Notes
            -----
            An Axes containing Slider(s) cannot also contain Plot or Scatter
            objects. All Sliders in the same Axes must use the same
            orientation. The GridSpec row (horizontal) or column (vertical)
            occupied by the Slider is made thin.

            Examples
            --------
            amplitude = control_ax.slider(
                name="Amplitude",
                start=0,
                stop=3,
                init=1,
            )
            """
            slider = self._slider(self, name, start, stop, init, step_res, axis)
            self.obj["slider"].append(slider)
            return slider


    def array(self, func=None):
        """Create a reactive NumPy Array.

        Parameters
        ----------
        func : callable or None, default=None
            Optional function evaluated with named inputs registered through
            the returned object's .update() method. When omitted, configure
            the Array with a built-in method such as .sample_range().

        Returns
        -------
        _array
            Reactive object whose .points property contains a NumPy ndarray.

        Examples
        --------
        # Built-in Display sampling:
        samples = d.array().sample_range(
            value=limit_slider,
            delta=spacing_slider,
        )

        # Custom Array function:
        samples = d.array(func=custom_function)
        samples.update({"scale": scale_slider})

        curve = ax.plot(func=lambda x: np.sin(x), points=samples)
        """
        array = self._array(self, func)
        self.arrays.append(array)
        return array

    def _build_arrays(self):
        """Build all Arrays in dependency order before Plot/Scatter objects."""
        visiting = set()
        built = set()
        for array in self.arrays:
            array._build(visiting, built)

    def ax(self, row, col):
        """Create an Axes region inside this display's GridSpec.

        Parameters
        ----------
        row, col : int or list[int, int]
            GridSpec row and column index, or a two-item [start, stop] span.
            The stop index is exclusive, following normal Python slicing.

        Returns
        -------
        _ax
            Axes wrapper on which to create Plot, Scatter, Slider, or
            coordinate transformations.

        Examples
        --------
        graph = d.ax(0, 0)
        controls = d.ax(1, [0, 2])

        Notes
        -----
        Create all Axes before calling `d.build()`. Keep Slider Axes
        separate from Plot/Scatter Axes.
        """
        ax = self._ax(self, row, col)
        self.axes.append(ax)
        return ax

    def get_fig_gs(self):
        """Create and return the Figure and its GridSpec layout.

        This is an internal build helper. Most users should call `.build()`
        instead of calling this method directly.
        """
        row_max = max(
            ax.row[1] if isinstance(ax.row, list) else ax.row + 1
            for ax in self.axes
        )

        col_max = max(
            ax.col[1] if isinstance(ax.col, list) else ax.col + 1
            for ax in self.axes
        )

        height_ratios = [100.0] * row_max
        width_ratios = [100.0] * col_max

        for ax in self.axes:
            sliders = ax.obj["slider"]

            if not sliders:
                continue

            if ax.obj["plot"] or ax.obj["scatter"]:
                raise ValueError(
                    "An axis containing slider(s) must contain only slider(s)."
                )

            orientations = {slider.axis for slider in sliders}

            if not orientations.issubset({0, 1}):
                raise ValueError(
                    f"slider axis must be 0 or 1, got {orientations}"
                )

            if len(orientations) != 1:
                raise ValueError(
                    "All sliders inside the same axis must use the same orientation."
                )

            orientation = next(iter(orientations))

            rows = (
                range(ax.row[0], ax.row[1])
                if isinstance(ax.row, list)
                else [ax.row]
            )

            cols = (
                range(ax.col[0], ax.col[1])
                if isinstance(ax.col, list)
                else [ax.col]
            )

            # Horizontal slider: thin row.
            if orientation == 0:
                for row in rows:
                    height_ratios[row] = 1.0

            # Vertical slider: thin column.
            else:
                for col in cols:
                    width_ratios[col] = 1.0

        self.gs = GridSpec(
            row_max,
            col_max,
            figure=self.fig,
            height_ratios=height_ratios,
            width_ratios=width_ratios,
            wspace=0.12,
            hspace=0.12,
        )

        return self.fig, self.gs
        
    def build(self):
        """Build and return the Matplotlib Figure from the declared objects.

        The method creates the Figure and GridSpec, builds every Axes and
        its Plot/Scatter/Slider objects, then applies the configured styles.

        Returns
        -------
        matplotlib.figure.Figure or None
            The completed Figure when `build_en=True`; otherwise None.

        Notes
        -----
        Configure Axes, objects, Dynamic links, transforms, and styles before
        calling this method. Call it once, then use `plt.show()` or
        `fig.savefig(...)`.

        Examples
        --------
        fig = d.build()
        plt.show()
        """
        if self.build_en == True:

            self._build_arrays()
            self.fig = plt.figure()

            fig_gs = self.get_fig_gs()

            for ax in self.axes:
                ax._build(fig_gs)

            # tất cả Matplotlib object đã tồn tại
            # giờ mới style
            style_manager._build(self)

            return self.fig