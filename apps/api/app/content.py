"""Original BhashaBridge demonstration material. Pending educator review."""
from .materials import make_document

BIO = """Osmosis and selective permeability
A selectively permeable membrane lets some substances cross while blocking others.
Consider two sugar solutions at the same temperature and pressure. If only water
can pass, net water movement is from the more dilute solution to the more
concentrated sugar solution. This process is called osmosis. Water moves in both
directions, but more crosses toward the higher sugar concentration initially.
For example, with 1% sugar on the left and 5% on the right, net water movement is
left to right. Sugar cannot cross this membrane. Predicting that water goes to
the less sugary side reverses the gradient. Evaporation is liquid becoming gas.
Filtration separates material through a barrier using a pressure difference."""

MATH = """Derivatives and instantaneous rate of change
For motion along a line, position x in metres changes with time t in seconds.
The derivative of position with respect to time is instantaneous velocity, in m/s.
It is the slope of the tangent to the position-time graph. For x(t) = t²,
the power rule gives dx/dt = 2t. At 2 seconds the position is 4 m and
the velocity is 4 m/s. At 3 seconds the position is 9 m and velocity is 6 m/s.
Position itself is not velocity. Dividing position by elapsed time here gives
average velocity from zero, not instantaneous velocity.
An integral accumulates changes. A mean averages values.
Position graph (points on x = t²)    Velocity graph (v = 2t)
x(m) |                              v(m/s) |
9    |         *                    6      |         *
4    |      *                       4      |      *
1    |   *                          2      |   *
0    *--1--2--3 t(s)                0      *--1--2--3 t(s)
Both graphs start at the origin. The position curve steepens while velocity
rises along a straight line. Vertical labels on the left are schematic."""


def demo(title, text):
    return make_document(title, "BhashaBridge original demo · pending educator review",
                         [text], text.encode())


DEMOS = {
    "osmosis": demo("Osmosis", BIO),
    "derivative": demo("Derivatives and rate of change", MATH),
}
