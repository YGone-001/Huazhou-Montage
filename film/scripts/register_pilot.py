#!/usr/bin/env python3
"""Run the shared-horizon registrar in an isolated seven-shot workspace."""

import hashlib
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import register_horizons as registrar

FILM = Path(__file__).resolve().parent.parent


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def pilot_override(source, shot):
    # Reviewed coordinates are valid only for the exact image they were sampled on.
    if not shot.get("edgeSamples") or hashlib.sha256(source.read_bytes()).hexdigest() != shot.get("sha256"):
        return None
    samples = np.asarray(shot["edgeSamples"], dtype=float) - shot["trimOffset"]
    points = np.column_stack((samples, np.ones(len(samples))))
    a, x, y, inliers, rms, _ = registrar.fit_parabola(points)
    return {"apex": [x, y], "a": a}, {"points": len(points), "inliers": inliers, "rmsSourcePx": rms}


def main():
    spec = read_json(FILM / "data/pilot-shotlist.json")
    out = FILM / "out"
    images = FILM / "public/pilot_shots"
    with TemporaryDirectory(prefix="huazhou-pilot-") as cwd:
        registrar.ROOT = Path(cwd)
        registrar.RAW = registrar.ROOT / "public/shots_raw"
        registrar.OUT_SHOTS = registrar.ROOT / "public/shots"
        data = registrar.ROOT / "data"
        data.mkdir()
        registrar.RAW.mkdir(parents=True)
        overrides, review = {}, {}
        for shot in spec["shots"]:
            source = FILM / shot["source"]
            if not source.is_file():
                raise SystemExit(f"Missing pilot source: {source}")
            shot_id = shot["id"]
            shutil.copyfile(source, registrar.RAW / (shot_id + source.suffix))
            measured = pilot_override(source, shot)
            if measured:
                overrides[shot_id], review[shot_id] = measured

        result_path = data / "registration.json"
        previous_args = sys.argv
        sys.argv = [__file__]
        try:
            print("Native auto detection:")
            registrar.main()
            auto = read_json(result_path)
            if overrides:
                (data / "registration_overrides.json").write_text(json.dumps(overrides), encoding="utf-8")
                print("Native registration with reviewed contour points:")
                registrar.main()
        finally:
            sys.argv = previous_args

        actual = read_json(result_path)
        out.mkdir(exist_ok=True)
        images.mkdir(exist_ok=True)
        for shot_id, record in actual.items():
            name = Path(record["src"]).name
            shutil.copyfile(registrar.OUT_SHOTS / name, images / name)
            record["src"] = f"pilot_shots/{name}"
            record["auto"] = {key: auto[shot_id][key] for key in ("apex", "a", "confidence", "inliers", "rms", "lift", "scale")}
            if shot_id in review:
                record["reviewedFit"] = review[shot_id]
            record["extraScale"] = round(record["scale"] / max(registrar.FW / record["w"], registrar.FH / (record["h"] - record["skyPad"])), 4)
            record["registeredSagittaPx"] = round(record["a"] / record["scale"] * (registrar.FW / 2) ** 2, 2)

        (out / "pilot-registration.json").write_text(json.dumps(actual, indent=2) + "\n", encoding="utf-8")
        shutil.copyfile(registrar.ROOT / "out/registration_sheet.jpg", out / "pilot-registration-sheet.jpg")


if __name__ == "__main__":
    main()
