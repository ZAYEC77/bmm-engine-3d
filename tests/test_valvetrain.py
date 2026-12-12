import unittest
from models.build import top_shapes, top_poses, event_lift
class TestValvetrain(unittest.TestCase):
    def test_shapes(self):
        for name,q in top_shapes().items():
            self.assertTrue(q.val().isValid(),name)
            self.assertEqual(len(q.solids().vals()),1,name)
    def test_poses(self):
        self.assertEqual(len(list(top_poses(0))),42)
        for i,deg in [(0,0),(2,180),(3,360),(1,540)]:
            self.assertAlmostEqual(event_lift(deg,i,'pd'),3)
            self.assertAlmostEqual(event_lift(deg+720,i,'pd'),3)
        self.assertEqual(list(top_poses(720))[0][3],-360)

    def test_camshaft_export_is_closed(self):
        import trimesh
        from models.build import camshaft, mesh as export_mesh
        shape=camshaft()
        payload=export_mesh(shape)
        mesh=trimesh.Trimesh(vertices=payload['vertices'],faces=payload['faces'],process=False)
        mesh.merge_vertices(digits_vertex=5)
        self.assertTrue(mesh.is_watertight)
        self.assertTrue(mesh.is_winding_consistent)
        volume=shape.val().Volume()
        self.assertLess(abs(mesh.volume-volume)/volume, .001)
