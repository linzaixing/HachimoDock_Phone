"""Physical-envelope checks; set MODEL to a previous revision for comparison."""
import os
from itertools import combinations
import math
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HERE = Path(__file__).resolve().parent
MODEL = Path(os.environ.get("MODEL", HERE / "hachimodock_r06.sculta"))
SCULTA = os.environ.get("SCULTA", str(Path.home() / ".local/bin/sculta"))
PRINTED = ("base", "base_lid", "bearing_keeper", "rotor", "servo_coupler", "typec_adapter",
           "wedge_60deg", "wedge_rear_cover")


def solid(mesh):
    result = Manifold(Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))
    if result.is_empty():
        raise ValueError(f"Invalid mesh: {result.status()}")
    return result


def box(size, center):
    return Manifold.cube(size, True).translate(center)


def segment(a, b, diameter):
    a, b = np.array(a), np.array(b)
    matrix = trimesh.geometry.align_vectors((0,0,1), b-a)
    mesh = trimesh.creation.cylinder(radius=diameter/2, height=np.linalg.norm(b-a), sections=16)
    mesh.apply_transform(matrix)
    mesh.apply_translation((a+b)/2)
    return solid(mesh)


def door_with_latch_pressed(source, travel):
    for name in ("_flex_center_block", "_top_snap_barb"):
        line = next(line for line in source.splitlines() if line.startswith(name+" = "))
        source = source.replace(line, f"{line} | move(0,0,-{travel})")
    line = next(line for line in source.splitlines() if line.startswith("_thumb_grooves = "))
    source = source.replace(line,line.replace("DOOR_Z0+z",f"DOOR_Z0+z-{travel}"))
    for side, sign in (("left",-1),("right",1)):
        name = f"_flex_{side}_beam"
        line = next(line for line in source.splitlines() if line.startswith(name+" = "))
        source = source.replace(line, f"{name} = xz_profile([({sign*16.2},DOOR_Z0+34.2),"
                                f"({sign*5.8},DOOR_Z0+34.2-{travel}),"
                                f"({sign*5.8},DOOR_Z0+35.0-{travel}),"
                                f"({sign*16.2},DOOR_Z0+35.0)],30,32)")
    return source


class Fit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.source = MODEL.read_text()
        cls.cache = {}

    @classmethod
    def part(cls, expr):
        if expr not in cls.cache:
            path = Path(cls.temp.name) / "probe.stl"
            run = subprocess.run([SCULTA, "eval", "--strict", "--out", str(path), "-"],
                                 input=f"{cls.source}\nprobe_part = {expr}\n", text=True,
                                 capture_output=True)
            if run.returncode:
                raise RuntimeError(run.stderr)
            cls.cache[expr] = solid(trimesh.load_mesh(path))
        return cls.cache[expr]

    def test_servo_plug_crosses_assembled_mount(self):
        base, servo = self.part("base"), self.part("sg90_servo")
        # 9 x 4 x 12 reference plug, 0.2 mm margin on every face.
        for x in np.linspace(-26, -12.9, 28):
            plug = box((12.4, 9.4, 4.4), (x, 0, 6.6))
            self.assertLess((plug ^ base).volume(), 1e-4, f"base at X={x:.2f}")
            self.assertLess((plug ^ servo).volume(), 1e-4, f"servo at X={x:.2f}")

    def test_journal_radial_play_is_reduced(self):
        journal = self.part("_rotor_journal")
        bx = journal.bounding_box()
        self.assertGreaterEqual(bx[3] - bx[0], 24.89)
        self.assertLess(bx[3] - bx[0], 25.0)

    def test_folded_phone_and_slab_have_clearance_in_seats(self):
        wedge = self.part("wedge_60deg")
        for name, w, t, h, floor in (("Flip5", 71.9, 15.1, 85.1, 14.5),
                                      ("slab", 76.0, 8.8, 152.0, 13.5)):
            phone = box((w, t, h), (0, -1.45-t/2, floor+h/2)).rotate((-30,0,0))
            phone = phone.translate((0,-24, float(os.environ.get("FACE_Z", "59.9641016"))))
            for travel in (0,0.5,1,2,5,15):
                inserted = phone.translate((0,travel/2,travel*math.sqrt(3)/2))
                self.assertLess((inserted ^ wedge).volume(), 1e-3, f"{name} at {travel} mm")

    def test_nominal_assembly_has_no_volume_overlap(self):
        names = (*PRINTED, "sg90_servo", "bearing_6805", "shaft_clip_ref", "dowel_left_ref", "dowel_right_ref")
        parts = {name:self.part(name) for name in names}
        for a,b in combinations(parts,2):
            with self.subTest(a=a,b=b):
                self.assertLess(abs((parts[a] ^ parts[b]).volume()), 1e-4)

    def test_both_bearing_races_have_axial_retention(self):
        bearing, clip, lid = map(self.part, ("bearing_6805", "shaft_clip_ref", "base_lid"))
        for a,b in ((bearing,lid), (clip,bearing)):
            self.assertLess((a.translate((0,0,.15)) ^ b).volume(), 1e-4)
            self.assertGreater((a.translate((0,0,.45)) ^ b).volume(), 1)

    def test_hard_parts_rotate_through_commanded_range(self):
        for name in ("wedge_60deg", "wedge_rear_cover", "rotor", "servo_coupler", "shaft_clip_ref"):
            part = self.part(name)
            for angle in range(-75,76,5):
                moved = part.rotate((0,0,angle))
                for static in ("base", "base_lid", "bearing_keeper", "typec_adapter"):
                    with self.subTest(part=name, at=angle, against=static):
                        self.assertLess(abs((moved ^ self.part(static)).volume()), 1e-4)

    def test_typec_adapter_path_and_shoulder(self):
        base, adapter = self.part("base"), self.part("typec_adapter")
        for y in (0,.5,1,2,3,4):
            self.assertLess(abs((adapter.translate((0,y,0)) ^ base).volume()), 1e-4)
        opening = box((12.18,5,6.18), (0,34.9,14.5))
        self.assertLess((opening ^ adapter).volume(),1e-4)
        collar = box((12.5,1.56,6.5),(0,35.8,14.5)) ^ adapter
        self.assertGreater(collar.volume(),1)

    def test_removable_door_has_an_opening_and_withdrawal_path(self):
        cls = type(self)
        original = cls.source
        cls.source = door_with_latch_pressed(original, 1.4)
        try:
            pressed = self.part("wedge_rear_cover | color(.7,.6,.4)")
        finally:
            cls.source = original
        stand, unpressed = self.part("wedge_60deg"), self.part("wedge_rear_cover")
        self.assertGreater((stand ^ unpressed.translate((0,1,0))).volume(), 1)
        for angle in np.linspace(0,9,46):
            pivot = pressed.translate((0,-30.05,-60)).rotate((-angle,0,0)).translate((0,30.05,60))
            overlap = stand ^ pivot
            self.assertLess(overlap.volume(), 1e-4, f"at {angle:.1f}°, {overlap.bounding_box()}")
        for dz in np.linspace(0,3.4,35):
            self.assertLess((stand ^ pivot.translate((0,0,dz))).volume(), 1e-4, f"lift {dz:.1f} mm")

    def test_cable_routes_at_sampled_pan_angles(self):
        rotor, coupler = self.part("rotor"),self.part("servo_coupler")
        fixed = [self.part(name) for name in ("base", "base_lid", "bearing_keeper", "sg90_servo")]
        for angle in (-75,-60,-45,-30,-15,0,15,30,45,60,75):
            turn = math.radians(angle)
            def xy(radius, at, z):
                return (radius*math.cos(at), radius*math.sin(at), z)
            points = [(0,0,56),(0,0,44),(0,0,40),xy(4,turn,38.5),xy(12,turn,38.0),xy(18,turn,37.5)]
            points.extend(xy(20,mid,36.7) for mid in np.linspace(turn+.13,math.pi/2,13))
            points.extend([(0,24,31),(0,25,22),(0,29,14.5)])
            obstacles = [*fixed,rotor.rotate((0,0,angle)),coupler.rotate((0,0,angle))]
            for a,b in zip(points,points[1:]):
                wire = segment(a,b,3.5)
                for i,obj in enumerate(obstacles):
                    self.assertLess((wire ^ obj).volume(),1e-4, f"angle {angle}, segment {a} to {b}, object {i}")


if __name__ == "__main__":
    unittest.main()
