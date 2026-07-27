import numpy as np
import math as m
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider
from matplotlib.gridspec import GridSpec
from matplotlib.collections import LineCollection
from rich import print
import copy

class _dynamic:
    def __init__(self):
        self.link_dict = {}

    def update(self,*args): # name,obj or data

        if len(args) == 2:
            name, obj = args

            if not isinstance(name,str):
                raise ValueError(f"value {name} is not str, type of name is {type(name)}")

            if name not in self.link_dict:
                self.link_dict[name] = obj
                if hasattr(obj,"val"):
                    obj._import(self)

        elif len(args) == 1:
            self.data = args[0]

            if not isinstance(self.data,dict):
                raise ValueError(f"data is not dict, type of data is {type(self.data)}")

            self.link_dict.update(self.data)

            for name in self.data:
                if hasattr(self.data[name],"val"):
                    self.data[name]._import(self)

        else:
            raise ValueError(f"{len(args)} > 2")

    def _cal(self,_=None):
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
    def __init__(self, ax, func, control, axis, ref_axis=None):
        self.ax = ax
        self.func = func
        self.control = control
        self.axis = axis
        self.ref_axis = ref_axis

        self.control._import(self)

    def apply(self, coor):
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
    def __init__(self):
        self.style_dict = {}
        self.owner = None

    # .style("dark")
    def __call__(self, style=None):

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
    @property
    def style(self):
        style_manager.owner = self
        return style_manager

        


class display(_stylable):
    def __init__(self,span,step,neg=True,build_en=True):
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

    class _ax(_stylable):
        def __init__(self,display,row,col):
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

        class _plot(_dynamic,_stylable):
            def __init__(self,ax,func=None,kind="line-graph",resolution=10,coordinate=None):

                super().__init__()

                self.ax = ax
                self.kind = kind
                self.func = func
                self.y = None

                self.coordinate = coordinate
                self.resolution = resolution

            def _build(self,artist):

                self.artist = artist

                if self.kind == "separated":
                    self.build = LineCollection(segments=self.coordinate)

                elif self.kind == "line-graph":
                    self._cal()
                    self.coordinate = np.column_stack(
                        (self.ax.display.points,
                        self.y)
                    )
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

            def _update(self, _=None):
                if self.kind == "line-graph":
                    self._cal()

                    self.coordinate = np.column_stack((
                        self.ax.display.points,
                        self.y
                    ))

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
        
        def plot(self,func=None,kind="line-graph",resolution=10,coordinate=None):
            plot = self._plot(self,func,kind,resolution,coordinate)
            self.obj["plot"].append(plot)
            return plot

        class _scatter(_dynamic,_stylable):
            def __init__(self,ax,func=None,kind="pointer",resolution=10):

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
                        f"""scatter kind "{self.kind}" is undefind. kind variable only has "pointer", "line-space"."""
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

        def scatter(self,func=None,kind="pointer",resolution=10):
            scatter = self._scatter(self,func,kind,resolution)
            self.obj["scatter"].append(scatter)
            return scatter

        class _slider(_stylable):
            def __init__(self,ax,name,start,stop,init,step_res=1,axis=0): # 0 is horizontal 1 is vertical; step resolute is how many x, 1 is the least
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

                self.update_list=[]

            def _import(self,value):
                self.update_list.append(value)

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

            @property
            def val(self):
                if hasattr(self,"build"):
                    return self.build.val
                return self.init

        def slider(self,name,start,stop,init,step_res=1,axis=0):
            slider = self._slider(self,name,start,stop,init,step_res,axis)
            self.obj["slider"].append(slider)
            return slider


    def ax(self,row,col):
        ax = self._ax(self,row,col)
        self.axes.append(ax)
        return ax

    def get_fig_gs(self):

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

        if self.build_en == True:

            self.fig = plt.figure()

            fig_gs = self.get_fig_gs()

            for ax in self.axes:
                ax._build(fig_gs)

            # tất cả Matplotlib object đã tồn tại
            # giờ mới style
            style_manager._build(self)

            return self.fig