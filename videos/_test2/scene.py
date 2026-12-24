import math
def build(k):
    k.sky(elev=46, azim=-50, turn=150); k.ground(x=(-7, 7), y=(0, 16), depth=4); k.details(40, 90)
    pit = k.cyl(1.5, 3, (0, 0, 1.6), sides=64, bevel=0); k.carve(pit)
    k.move(pit, [(.3, (0, 0, 1.6)), (1.5, (0, 0, .4))]); k.sound("dirt", .4)
    k.lawn()
    w = k.water((-1.5, 1.5), (.005, 1.5), -.3, .78); k.hide(w, 2)
    tank = k.group([k.cyl(.5, .9, (0, 0, .45), k.mat("tank", "#9AA5AB", .3, 1)), k.cyl(.53, .06, (0, 0, .9), k.mat("tank", "")), k.cyl(.53, .06, (0, 0, .1), k.mat("tank", ""))], (.9, 2.2, 0), "tank")
    k.pop(tank, .6); k.highlight(tank, 1.0, 1.5)
    wheel = k.group([k.cyl(.35, .07, (0, 0, 0), k.mat("steel", "#C9CED2", .2, 1))] + [k.box((.5, .05, .1), (0, 0, 0), k.mat("steel", ""))], (.9, 2.2, 1.05), "wheel"); k.spin(wheel, 0, 3, 6)
    for i in range(7): k.model("shrub_04", (-3 + i, 4 + (i % 3) * .5, 0), i * 47, 1 + .15 * (i % 3))
    k.model("planter_box_01", (-2.4, 1.2, 0), 20); k.model("rusted_spade_01", (1.75, .8, .1), 30)
    J = k.builder((-3.2, 2.2, 0), 0); k.walk(J, 0, 1.6, (-3.2, 2.2, 0), (-1.2, 2.6, 0)); k.pose(J, 2.0, armR=(-160, -20), armL=(-160, 20), head=(-8, 0))
    k.shots([(0, (0, -6.5, 2.2), (0, 1.5, .3), 42), (1.7, (.3, -4.6, 2.3), (0, 1, 0), 42, "glide"), (2.6, (.2, -3.5, .35), (0, 1, .1), 38, "whip")])
