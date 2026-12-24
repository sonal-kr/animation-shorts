import math
def build(k):
    k.sky(elev=50, azim=-40, turn=150); k.ground(x=(-7, 7), y=(-4, 14), depth=4)
    pit = k.cyl(1.7, 2, (0, 1.6, .4), sides=64, bevel=0); pit.scale = (1.25, .8, 1); k.carve(pit); k.lawn(stripes=1.1)
    k.water((-2.2, 2.2), (.1, 3.1), -.16, .5, color="#3F8F80", tint=.6)
    st = k.tex("brown_mud_dry", 1, tint=(2.6, 2.4, 2.2), sat=.3)
    for i in range(24):
        a = i / 24 * 6.283; r = k.rock(.24, i, st); r.location = (2.2 * math.cos(a), 1.6 + 1.45 * math.sin(a), .03); r.scale = (1, .8, .45); r.rotation_euler[2] = a + 1.57
    k.box((9, 2.4, .12), (0, 6.6, .06), k.mat("slab", "#D8CDBE", .8, 0, 0, 0, 0, .1, 20)); k.box((9, .3, 3), (0, 8, 1.5), k.mat("wall", "#E9E8E4", .7))
    k.model("garden_gnome", (-.9, -.55, 0), -10, 1.2); k.model("garden_hose_wall_mounted_01", (-1.2, 7.8, 1), 0, 1.3, only=0)
    k.model("potted_plant_02", (-2, 6.2, .12), 0, 1.3); k.model("potted_plant_02", (2, 6.2, .12), 120, 1.2)
    k.model("anthurium_botany_01", (.2, 3.7, 0), 0, 1.4)
    k.shots([(0, (0, -5.2, 3.1), (0, 2.2, .1), 40)])
