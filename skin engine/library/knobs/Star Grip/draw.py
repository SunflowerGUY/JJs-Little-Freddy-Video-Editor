# Library object "Star Grip" (knobs). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((26, 26, 29), still.r <= 1.0, still.dome(0.55))
    still.fill((46, 46, 50), still.r <= 0.46, still.turned(0.4))
    lobes = 0.74 + 0.085 * np.cos(turning.a * 7)
    star = (turning.r <= lobes) & (turning.r > 0.47)
    turning.fill((50, 50, 55), star, turning.dome(0.5))
    turning.fill((150, 150, 158), star & (turning.r > lobes - 0.035), turning.dome(0.8))
    turning.dot(0, 0.87, 0.085, (228, 38, 34, 255))
    return still.done(), turning.done()
