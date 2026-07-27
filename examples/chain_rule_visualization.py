import numpy as np
import math as m
import matplotlib.pyplot as plt
from rich import print

from personal_project_API import display 

size = [20]

d1 = display(10,0.001,build_en=True)

a1=d1.ax([0,2],[0,2])
a2=d1.ax(0,2)
a3=d1.ax(1,2)

a4=d1.ax(2,[0,5])
a5=d1.ax([0,2],3)
a6=d1.ax([0,2],4)

s1 = a4.slider(
    name="x",
    start=-10,
    stop=10,
    init=0
)

s2 = a5.slider(
    name="tx",
    start=0,
    stop=1,
    init=0,
    axis=1
)

s3 = a6.slider(
    name="ty",
    start=0,
    stop=1,
    init=0,
    axis=1
)

d = lambda x: np.ones_like(x)

f = lambda x: x + 0.4*np.sin(5*x)

g = lambda x: -np.cos(2*x) + .1*x**2 - .3*x

f_d = lambda x: (f(x+0.001) - f(x))/0.001

g_d = lambda x: (g(x+0.001) - g(x))/0.001

gf = lambda x: g(f(x))

gf_d = lambda x: g(f_d(x))

g_df = lambda x: g_d(f(x))

chain = lambda x: g_d(f(x)) * f_d(x)

# f
fp = a2.plot(f)
fp.update("x",d1.points)
fp.style.set_color("red")

fs = a2.scatter(f)
fs.update("x",s1)
fs.style.set_sizes(size)
fs.style.set_facecolor("red")

#f_d
f_dp = a2.plot(f_d)
f_dp.update("x",d1.points)
f_dp.style.set_color("yellow")
f_dp.style.set_linestyle("--")

f_ds = a2.scatter(f_d)
f_ds.update("x",s1)
f_ds.style.set_sizes(size)
f_ds.style.set_facecolor("yellow")

# g
gp = a3.plot(g)
gp.update("x",d1.points)
gp.style.set_color("red")

gs = a3.scatter(g)
gs.update("x",s1)
gs.style.set_sizes(size)
gs.style.set_facecolor("red")

#g_d
g_dp = a3.plot(g_d)
g_dp.update("x",d1.points)
g_dp.style.set_color("yellow")
g_dp.style.set_linestyle("--")

g_ds = a3.scatter(g_d)
g_ds.update("x",s1)
g_ds.style.set_sizes(size)
g_ds.style.set_facecolor("yellow")

#gf
gfp = a1.plot(gf)
gfp.update("x",d1.points)
gfp.style.set_color("red")

gfs = a1.scatter(gf)
gfs.update("x",s1)
gfs.style.set_sizes(size)
gfs.style.set_facecolor("red")

#gf_d
#gf_dp = a1.plot(gf_d)
#gf_dp.update("x",d1.points)
#gf_dp.style.set_color("yellow")
#gf_dp.style.set_linestyle("--")

#gf_ds = a1.scatter(gf_d)
#gf_ds.update("x",s1)
#gf_ds.style.set_sizes(size)
#gf_ds.style.set_facecolor("yellow")

#g_df
g_dfp = a1.plot(g_df)
g_dfp.update("x", d1.points)
g_dfp.style.set_color("green")
g_dfp.style.set_linestyle("--")

g_dfs = a1.scatter(g_df)
g_dfs.update("x", s1)
g_dfs.style.set_sizes(size)
g_dfs.style.set_facecolor("green")
#chain

"""chainp = a1.plot(chain)
chainp.update("x",d1.points)
chainp.style.set_color("white")
chainp.style.set_linestyle("--")

chains = a1.scatter(chain)
chains.update("x",s1)
chains.style.set_sizes(size)
chains.style.set_facecolor("white")"""

dp = a1.plot(d)
dp.update("x",d1.points)
dp.style.set_color("white")
dp.style.set_linestyle("--")

ds = a1.scatter(d)
ds.update("x",s1)
ds.style.set_sizes(size)
ds.style.set_facecolor("white")



a1.transform(f,s2,0)
a1.transform(
    lambda y, x: y * f_d(x),
    s3,
    1,
    ref_axis=0
)


d1.style("dark")

d1.build()

plt.show()