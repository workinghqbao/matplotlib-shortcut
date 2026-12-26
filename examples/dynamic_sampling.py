import numpy as np
import matplotlib.pyplot as plt

from mathplotlib_B_API import display

# ==========================================
# 1. DISPLAY
# ==========================================

d = display(span=10, step=0.05, neg=True)

ax_graph = d.ax(0, 0)
ax_amplitude = d.ax(1, 0)
ax_phase = d.ax(2, 0)
ax_limit = d.ax(3, 0)
ax_sample_delta = d.ax(4, 0)


# ==========================================
# 2. SLIDERS
# ==========================================

amplitude = ax_amplitude.slider(
    name="Amplitude",
    start=0,
    stop=3,
    init=1,
)

phase = ax_phase.slider(
    name="Phase",
    start=0,
    stop=10,
    init=1,
)

t_limit = ax_limit.slider(
    name="Sampling limit",
    start=-d.span if d.neg else 0,
    stop=d.span,
    init=1,
)

sample_delta = ax_sample_delta.slider(
    name="Sample spacing (delta)",
    start=abs(d.step),
    stop=5,
    init=1,
    step_res=1,
)


# ==========================================
# 3. SAMPLING FUNCTION
# ==========================================

def sample_range(value, delta):
    """Return samples with an approximately specified spacing."""

    lower_bound = -d.span if d.neg else 0
    tolerance = abs(d.step) * 1e-9

    if not np.isfinite(delta) or delta <= 0:
        raise ValueError("delta must be a positive finite number.")

    stride = max(
        1,
        int(np.floor(delta / abs(d.step) + 0.5))
    )

    mask = (
        (d.points >= lower_bound - tolerance) &
        (d.points <= value + tolerance)
    )

    return d.points[mask][::stride]


# ==========================================
# 4. MATHEMATICAL FUNCTIONS
# ==========================================

func1 = lambda x, a, f: a * np.cos(x + f)
func2 = lambda x, a, f: a * np.cos(x + f)


# ==========================================
# 5. REACTIVE ARRAY
# ==========================================

points1 = d.array(func=sample_range)

points1.update({
    "value": t_limit,
    "delta": sample_delta,
})


# ==========================================
# 6. CURVE 1: FULL SAMPLING
# ==========================================

curve1 = ax_graph.plot(
    func=func1,
    points=d.points,
)

curve1.update({
    "x": curve1.points,
    "a": amplitude,
    "f": phase,
})

curve1.style.set_color("cyan")
curve1.style.set_linewidth(2)


# ==========================================
# 7. CURVE 2: REACTIVE ARRAY SAMPLING
# ==========================================

curve2 = ax_graph.plot(
    func=func2,
    points=points1,
)

curve2.update({
    "a": amplitude,
    "f": phase,
})

curve2.style.set_color("orange")
curve2.style.set_linewidth(2)


# ==========================================
# 8. STYLE
# ==========================================

d.style("dark")

ax_graph.style.set_title("Dynamic Sampling")
ax_graph.style.set_xlabel("X")
ax_graph.style.set_ylabel("Y")


# ==========================================
# 9. BUILD
# ==========================================

fig = d.build()
plt.show()
