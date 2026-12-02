"""Quick shaded renders of the rig with matplotlib (painter's algorithm)."""
import sys, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import rig

TRIS = []
for name, shape, col, group, note in rig.parts:
    vs, fs = shape.val().tessellate(0.6, 0.4)
    V = np.array([[v.x, v.y, v.z] for v in vs])
    for f in fs:
        TRIS.append((V[list(f)], col, group))


def render(path, elev, azim, groups=None, highlight=None, title=None, lim=None, size=(10, 8)):
    fig = plt.figure(figsize=size, dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    polys, cols = [], []
    light = np.array([0.4, -0.5, 0.75]); light /= np.linalg.norm(light)
    for tri, col, g in TRIS:
        if groups and g not in groups:
            continue
        n = np.cross(tri[1] - tri[0], tri[2] - tri[0]); nn = np.linalg.norm(n)
        if nn == 0:
            continue
        sh = 0.45 + 0.55 * abs(np.dot(n / nn, light))
        c = np.array(col[:3])
        if highlight is not None and g not in highlight:
            c = 0.6 * c + 0.4 * np.array([0.93, 0.93, 0.93])
        polys.append(tri); cols.append(np.clip(c * sh, 0, 1))
    pc = Poly3DCollection(polys, facecolors=cols, edgecolors="none", linewidths=0)
    ax.add_collection3d(pc)
    if lim is None:
        lim = ((-400, 400), (-150, 250), (0, 680))
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_zlim(*lim[2])
    ax.set_box_aspect([lim[0][1] - lim[0][0], lim[1][1] - lim[1][0], lim[2][1] - lim[2][0]])
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    if title:
        ax.set_title(title, fontsize=13)
    plt.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    out = sys.argv[1]
    render(f"{out}/view_iso.png", 22, -58, title="POSEIDON CONTROL test rig")
    render(f"{out}/view_back.png", 18, 135, title="Rear view: generator and two-stage belt step-up")
    render(f"{out}/view_drivetrain.png", 10, -35, lim=((-90, 90), (-60, 140), (420, 650)),
           title="Hinge, belts, generator, encoder", size=(8, 8))
    render(f"{out}/view_electronics.png", 50, -70, lim=((80, 340), (-150, -45), (0, 80)),
           groups={"Electronics"}, title="Electronics enclosure", size=(9, 5))
