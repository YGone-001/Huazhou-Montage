import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

import cross_shot_horizon_qa as qa
import static_visual_master as static


class StaticVisualMasterTests(unittest.TestCase):
    def setUp(self):
        self.timeline = qa.read_json(qa.FILM / "data/timeline.json")

    def test_dining_shots_play_as_one_contiguous_chapter(self):
        shots = self.timeline["allShots"]
        food = ["S02", "S13", "S29", "S21", "S31", "S16", "S19"]
        first = next(index for index, shot in enumerate(shots) if shot["id"] == food[0])
        self.assertEqual([shot["id"] for shot in shots[first:first + len(food)]], food)
        self.assertEqual(shots[0]["id"], "S01")
        self.assertEqual(shots[-1]["id"], "S36")
        self.assertEqual(self.timeline["cuts"], [shot["from"] for shot in shots[1:]])
        self.assertEqual((len(shots), self.timeline["durationInFrames"], self.timeline["fps"]), (36, 720, 30))

    def test_real_holdout_pair_does_not_require_motion_neighborhood_in_still_mode(self):
        fit = {"apexX": 960, "apexY": 508, "sagitta": 151.2, "curvature": 151.2 / 960**2}
        y = 508 + 151.2 * ((qa.SAMPLE_X - 960)/960)**2
        measured = {"holdoutY": y.tolist(), "fit": fit, "targetMAE": 0, "maximumResidual": 0}
        dynamic = qa.compare(measured, measured, ([], []), "PASS")
        still = qa.compare(measured, measured, ([], []), "PASS", require_drift=False)
        self.assertEqual(dynamic["finalStatus"], "MANUAL_REVIEW_REQUIRED")
        self.assertEqual(still["finalStatus"], "PASS")
        self.assertIsNone(still["nearCutDriftP95"])

    def test_gate_rejects_out_of_order_pairs_and_missing_art(self):
        ids = [s["id"] for s in self.timeline["allShots"]]
        shots = [{"shotId": sid, "registeredStillHash": "digest", "registeredDimensions": [1920, 1080],
                  "hasPictureContent": True, "staticGeometryStatus": "PASS", "compositionStatus": "PASS",
                  "culturalAuthenticityStatus": "PASS", "typographyStatus": "PASS"} for sid in ids]
        cuts = [{"previousShot": a, "nextShot": b, "cutFrame": f, "finalStatus": "PASS"}
                for a, b, f in zip(ids[:-1], ids[1:], self.timeline["cuts"], strict=True)]
        self.assertTrue(all(static.gate_result(shots, cuts, self.timeline).values()))
        cuts.reverse()
        self.assertFalse(static.gate_result(shots, cuts, self.timeline)["GATE_STATIC_CROSS_SHOT_ALIGNMENT"])
        shots[0]["historicalComparisonOnly"] = True
        self.assertFalse(static.gate_result(shots, cuts, self.timeline)["GATE_STATIC_ASSET_COMPLETENESS"])
        self.assertFalse(static.gate_result(shots, cuts, self.timeline)["GATE_NO_PLACEHOLDERS"])
        shots[0]["historicalComparisonOnly"] = False
        shots[0]["hasPictureContent"] = False
        self.assertFalse(static.gate_result(shots, cuts, self.timeline)["GATE_NO_PLACEHOLDERS"])

    def test_failed_preflight_never_calls_encoder(self):
        with TemporaryDirectory() as tmp, patch.object(static, "OUT", Path(tmp)), patch.object(static.subprocess, "run") as run:
            static.write_json(Path(tmp) / "static-cut-qa.json", {"cuts": []})
            with self.assertRaisesRegex(SystemExit, "preflight is open"):
                static.render_review({"shots": []}, self.timeline)
            run.assert_not_called()

    def test_uniform_registration_covers_frame(self):
        pixels = np.full((540, 960, 3), 255, dtype=np.uint8)
        frame, transform = static.register(pixels, {"scale": 1.95, "leftPx": 24, "topPx": 12.6}, 960, 507.6)
        self.assertEqual(frame.shape, (1080, 1920, 3))
        self.assertEqual(int(frame.min()), 255)
        self.assertGreaterEqual(transform["scale"], 2)


if __name__ == "__main__":
    unittest.main()
