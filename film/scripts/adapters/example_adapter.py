"""Template adapter for scripts/gen_shots.py --adapter. Copy it, then fill in generate().

Contract
--------
generate(prompt, size, out_path, *, aspect, ref=None, refnote=None, shot) -> str | None

  prompt    full text prompt for this shot (already filled from data/shotlist.json)
  size      "WIDTHxHEIGHT" target, e.g. "1920x1080" (pick the closest size your model supports;
            any size works as long as the aspect matches: registration rescales)
  out_path  where to write the image, e.g. public/shots_raw/s01_honey.png
  aspect    "16:9", "9:16", ...
  ref       optional path to a reference photo (shotlist field "ref"); pass it as an image
            input if your model supports image references / editing, else ignore it
  refnote   what to take from the reference (landmark, material, colour)
  shot      the raw shotlist entry, for any extra per-shot fields you add

Write exactly one image. Return the path actually written if it differs from out_path
(e.g. ".jpg" instead of ".png"), otherwise return None. Raise on failure; gen_shots.py retries.
Read API keys from your own environment variables; never hard-code them here.
"""


def generate(prompt, size, out_path, *, aspect, ref=None, refnote=None, shot=None):
    # Example shape of an implementation:
    #   img_bytes = my_client.images.generate(prompt=prompt, size=size, image=ref)
    #   open(out_path, "wb").write(img_bytes)
    #   return None
    raise NotImplementedError("Implement generate() for your image model, then pass --adapter this_file.py")
