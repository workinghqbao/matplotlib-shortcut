import numpy as np
import math as m
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider
from matplotlib.gridspec import GridSpec
from matplotlib.collections import LineCollection
from rich import print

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
    def __init__(self, ax, func, control, axis):
        self.ax = ax
        self.func = func
        self.control = control
        self.axis = axis

        self.control._import(self)

    def apply(self, coor):
        coor = coor.copy()

        old = coor[..., self.axis]
        new = self.func(old)

        ratio = self.control.val

        coor[..., self.axis] = (
            old * (1 - ratio)
            + new * ratio
        )

        return coor

    def _update(self, _=None):
        self.ax._update_transform()

    
        


class display:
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

    class _ax:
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

        def transform(self, func, control, axis):
            transform = _transform(
                self,
                func,
                control,
                axis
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

        class _plot(_dynamic):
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

        class _scatter(_dynamic):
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

                    self.coordinate = np.column_stack((
                        self.ax.display.points,
                        self.y
                    ))

                    self.build = self.artist.scatter(
                        self.ax.display.points,
                        self.y
                    )

                elif self.kind == "space":

                    grid = self.ax.display.points[::self.resolution - 1]

                    X,Y = np.meshgrid(grid, grid)
                    self.coordinate = np.column_stack((X.ravel(),Y.ravel()))

                    self.build = self.artist.scatter(
                        self.coordinate[:,0],
                        self.coordinate[:,1]
                    )

                else:
                    raise ValueError(
                        f"""scatter kind "{self.kind}" is undefind. kind variable only has "pointer", "line-space"."""
                        )

            def _update(self, _=None):
                if self.kind == "pointer":
                    self._cal()

                    self.coordinate = np.column_stack((
                        self.ax.display.points,
                        self.y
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

        class _slider:
            def __init__(self,ax,name,start,stop,init,step_res=1,is_int=False,axis=0): # 0 is horizontal 1 is vertical; step resolute is how many x, 1 is the least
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
                self.is_int = is_int
                self.axis = axis

                self.update_list=[]

            def _import(self,value):
                self.update_list.append(value)

            def _build(self,artist):
                self.artist = artist

                self.build = Slider(
                    
                    ax=self.artist,
                    label=self.name,
                    valmin=self.start,
                    valmax=self.stop,
                    valinit=self.init,
                    valstep=self.step,
                    orientation="horizontal" if self.axis == 0 else "vertical"
                    )

                for value in self.update_list:
                    self.build.on_changed(value._update)

            @property
            def val(self):
                if hasattr(self,"build"):
                    return self.build.val
                return self.init

        def slider(self,name,start,stop,init,step_res=1,is_int=False,axis=0):
            slider = self._slider(self,name,start,stop,init,step_res,is_int,axis)
            self.obj["slider"].append(slider)
            return slider


    def ax(self,row,col):
        ax = self._ax(self,row,col)
        self.axes.append(ax)
        return ax

    def get_fig_gs(self):
        # get max min gs
        row_max = max(
            ax.row[1] if isinstance(ax.row, list)
            else ax.row + 1
            for ax in self.axes
        )

        col_max = max(
            ax.col[1] if isinstance(ax.col, list)
            else ax.col + 1
            for ax in self.axes
        )
        
        self.gs = GridSpec(
            row_max,
            col_max,
            figure=self.fig
        )

        return self.fig, self.gs
        
    def build(self):
        if self.build_en == True:
            self.fig = plt.figure()
            fig_gs = self.get_fig_gs()
            for ax in self.axes:
                ax._build(fig_gs)









d1 = display(10,0.01,build_en=True)

a1=d1.ax([0,2],[0,2])
a2=d1.ax(0,2)
a3=d1.ax(1,2)
a4=d1.ax(2,[0,3])
a5=d1.ax([0,3],3)

p1 = a1.plot(lambda x, t: np.sin(x + t),kind="line-graph")
space = a1.plot(kind="grid",resolution = 100)

p2 = a2.plot(lambda x: np.abs(x),kind="line-graph")

p3 = a3.plot(lambda x, t: np.sin(x + t), kind="line-graph")

s1 = a4.slider(
    "t",
    0.,
    10.,
    0.,
    axis = 0
)

s2 = a5.slider(
    "t",
    0.,
    1.,
    0.,
    axis = 1
)

p1.update({"x": d1.points, "t": s1})
p2.update({"x": d1.points})
p3.update({"x": d1.points, "t": s1})

a1.transform(
    lambda x: np.abs(x),
    s2,
    axis=1
)



d1.build()

plt.show()