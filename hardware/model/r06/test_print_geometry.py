"""Geometric regression checks for the R06 print orientation."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from shapely import Polygon
import trimesh

HERE = Path(__file__).resolve().parent
MODEL = Path(os.environ.get('MODEL', HERE / 'hachimodock_r06.sculta'))
SCULTA = os.environ.get('SCULTA', str(Path.home() / '.local/bin/sculta'))


class PrintGeometry(unittest.TestCase):
    def part(self, name):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'probe.stl'
            subprocess.run([SCULTA, 'eval', '--strict', '--out', path, '-'],
                           input=MODEL.read_text() + f'\nexport_part = {name}\n',
                           text=True, capture_output=True, check=True)
            return trimesh.load_mesh(path)

    def test_wedge_has_no_annular_ledge_above_print_bed(self):
        wedge = self.part('wedge_60deg')
        lower, upper = wedge.section_multiplane([0, 0, 0], [0, 0, 1], [56.49, 56.51])
        exposed = upper.polygons_full[0].difference(lower.polygons_full[0].buffer(.05)).area
        self.assertLess(exposed, 2.0, f'{exposed:.1f} mm² of newly exposed footprint')

    def test_keeper_screw_hole_has_two_line_widths_inside_and_out(self):
        keeper = self.part('bearing_keeper')
        for z in (40.46, 40.65, 41.25, 42.85, 45.95):
            with self.subTest(z=z):
                section, = keeper.section_multiplane([0, 0, 0], [0, 0, 1], [z])
                material, = section.polygons_full
                bore, *holes = sorted(material.interiors, key=lambda ring: Polygon(ring).area, reverse=True)
                self.assertEqual(len(holes), 4)
                web = min(min(hole.distance(bore), hole.distance(material.exterior)) for hole in holes)
                self.assertGreaterEqual(web, .90, f'keeper screw web is {web:.2f} mm')


if __name__ == '__main__':
    unittest.main()
