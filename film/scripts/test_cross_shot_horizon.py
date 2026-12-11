import json
import math
import unittest
from unittest.mock import patch

import numpy as np

import asset_registry as registry
import cross_shot_horizon_qa as qa
import register_horizons as general
import register_plan_a_stage2 as stage2


class RegistrationTests(unittest.TestCase):
    def test_curvature_scale_preserves_units(self):
        target = general.TARGET_A
        for ratio in (0.8, 1.0, 1.25):
            for source_density in (0.75, 1.0, 1.25):
                with self.subTest(ratio=ratio, density=source_density):
                    a = ratio * target / source_density
                    scale = general.curvature_scale(a, target)
                    self.assertAlmostEqual(a / scale, target)
        old_scale = math.sqrt(1 / 1.25)
        self.assertAlmostEqual(1.25 / old_scale, 1.3975424859)

    def test_degenerate_curvatures(self):
        for value in (0, -general.TARGET_A, 1e-9, math.nan, math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                general.curvature_scale(value)

    def test_same_optical_solution_despite_different_padding_policies(self):
        for width, height, x, y in ((1920, 1080, 954, 513), (2400, 1350, 1130, 630)):
            expected = 1.25 * 1920 / width
            curv = expected * general.TARGET_A
            detected = {"apex": [x, y], "a": curv}
            with patch.object(stage2.chd, "detect_arc_lab", return_value=detected):
                ax, ay, scale = stage2.solve_registration(np.zeros((height,width,3), np.uint8), {"crest": (0.4,0.55)})
            _, _, _, unconstrained = general.solve_scale(width,height,x,y,curv)
            self.assertAlmostEqual(scale, unconstrained)
            self.assertEqual((ax, ay), (x, y))
            self.assertLessEqual(960-ax*scale, 0)
            self.assertLessEqual(507.6-ay*scale, 0)

    def test_incompatible_crop_fails(self):
        with patch.object(stage2.chd,"detect_arc_lab",return_value={"apex":[100,520],"a":general.TARGET_A}):
            with self.assertRaisesRegex(ValueError, "incompatible crop"):
                stage2.solve_registration(np.zeros((1080,1920,3), np.uint8), {"crest": (0.4,0.55)})


class PhysicalEdgeTests(unittest.TestCase):
    def setUp(self):
        self.config = qa.read_json(qa.FILM/"data/film.config.json")
        self.timeline = qa.read_json(qa.FILM/"data/timeline.json")
        self.camera = qa.camera_at(48,self.timeline,self.config)
        self.region = {"centerline":[[x,float(qa.target_at(x,self.camera,151.2))] for x in range(0,1921,40)],
                       "halfBandPx":30, "luminanceSign":-1}

    def image(self, offset_x=0, offset_y=0, a=151.2, second_edge=False):
        xs=np.arange(1920)
        curve=507.6+offset_y+a*((xs-960-offset_x)/960)**2
        ys=np.arange(1080)[:,None]
        levels=np.where(ys<curve,224,48)
        if second_edge:
            levels=np.where((ys>=curve-20)&(ys<curve-10),48,levels)
        return np.repeat(levels.astype(np.uint8)[:,:,None],3,axis=2)

    def measure(self, image, region=None):
        return qa.measure_edge(image,region or self.region,self.camera,self.config)

    def test_separate_holdout_and_exact_pair(self):
        self.assertFalse(set(qa.SAMPLE_X)&set(qa.FIT_X))
        m=self.measure(self.image())
        result=qa.compare(m,m,([m],[m]),"PASS")
        self.assertEqual(result["geometryStatus"],"PASS")
        self.assertEqual(result["finalStatus"],"PASS")
        self.assertEqual(result["commonCoverage"],1.0)

    def test_translation_and_curvature_are_not_normalized_away(self):
        baseline=self.measure(self.image())
        for var in ({"offset_y":15},{"offset_x":22},{"a":171}):
            with self.subTest(var=var):
                changed=self.measure(self.image(**var))
                result=qa.compare(baseline,changed,([baseline],[changed]),"PASS")
                self.assertEqual(result["geometryStatus"],"FAIL")

    def test_flat_target_self_comparison_and_competition(self):
        for image in (np.zeros((1080,1920,3), np.uint8), self.image(a=0),self.image(second_edge=True)):
            measured=self.measure(image)
            result=qa.compare(measured,measured,([measured],[measured]),"PASS")
            self.assertEqual(result["geometryStatus"],"MANUAL_REVIEW_REQUIRED")

    def test_occlusion_counts_against_fixed_denominator(self):
        edge=self.measure(self.image(), self.region|{"occlusionRegions":[[200,680]]})
        self.assertLess(edge["coverage"],0.8)
        self.assertIsNone(qa.pair_metrics(edge,edge)["pairwiseMAE"])
        self.assertIsNone(qa.compare(edge,edge,([edge],[edge]),"PASS")["apexDeltaX"])

    def test_temporal_shift_and_missing_neighborhood(self):
        good=self.measure(self.image())
        drift=self.measure(self.image(offset_y=27))
        self.assertEqual(qa.compare(good,good,([good],[drift]),"PASS")["geometryStatus"],"FAIL")
        self.assertEqual(qa.compare(good,good,([good],[None]),"PASS")["geometryStatus"],"MANUAL_REVIEW_REQUIRED")

    def test_fingerprint_invalidates_edges(self):
        identity={"sourceMatches":True,"renderInputMatches":True,"sourceHash":"source","renderInputHash":"render"}
        loc={"sourceHash":"source","renderInputHash":"render","approvedFrameRange":[10,20],
             "videoHash":"film","edgeSearchRegion":self.region}
        self.assertIs(qa.approved_region(loc,identity,10,"film"),self.region)
        self.assertIsNone(qa.approved_region(loc,identity,10,"replacement"))
        self.assertIsNone(qa.approved_region(loc,identity|{"renderInputHash":"replacement"},10,"film"))
        self.assertIsNone(qa.approved_region(loc,identity,20,"film"))

    def test_zoom_window_tracks_the_real_camera(self):
        montage_last = self.timeline["montage"]["to"] - 1
        for frame,zoom in ((0,1.0),(montage_last,1.028),(719,1.028)):
            np.testing.assert_allclose(qa.camera_at(frame,self.timeline,self.config),(960,507.6,zoom))
        self.assertLess(qa.target_at(1800,qa.camera_at(montage_last,self.timeline,self.config),151.2),
                        qa.target_at(1800,self.camera,151.2))

    def test_asset_integrity_and_transition_frames(self):
        assets=json.loads((qa.FILM/"data/asset-registry.json").read_text(encoding="utf8"))["assets"]
        self.assertEqual([error for item in assets for error in registry.validate_entry(item)],[])
        p03=next(item for item in assets if item["shotId"]=="P03_MOTION")
        s02=next(slot for slot in self.timeline["allShots"] if slot["id"] == "S02")
        frame=qa.source_frame(p03,s02,s02["to"] - 1,30)
        self.assertEqual((p03["fps"],frame["renderInputRate"],frame["renderInputFrame"]),(24,30,29))
        self.assertAlmostEqual(frame["inputTimestampSec"],29/30)
        self.assertEqual(len(self.timeline["allShots"]),36)
        self.assertEqual(len(self.timeline["cuts"]),35)
        self.assertEqual(self.timeline["allShots"][-1]["to"],720)

    def test_temporal_correction_matches_the_render_transform(self):
        asset={"mediaType":"video","fps":30,"validFrameRange":[6,20],
               "registration":{"scale":1.5,"apex":[640,338.4],"apexX":960},
               "temporalStabilization":[{"frame":8,"dScale":1.01,"dx":3,"dy":-4,"usable":True}]}
        transform=qa.local_transform(asset,{"from":48,"id":"S02"},50,30,(960,507.6,1.02))
        self.assertAlmostEqual(transform["scale"],1.5*1.01*1.02)
        self.assertAlmostEqual(transform["leftPx"],960-640*transform["scale"]+3*1.02)
        self.assertAlmostEqual(transform["topPx"],507.6-338.4*transform["scale"]-4*1.02)


if __name__ == "__main__":
    unittest.main()
