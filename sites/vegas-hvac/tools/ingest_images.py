#!/usr/bin/env python
"""
IMAGE INGEST — you generate, the pipeline does everything else.

    1. drop PNG/JPG/WebP files into  sites/<site>/incoming/
    2. python tools/ingest_images.py

WHAT IT DOES TO EVERY FILE
--------------------------
    COMPLIANCE SCAN   filename + your caption are checked against the claims we may not
                      make. "technician", "our-team", "van", "crew" -> REJECTED, not
                      warned. A photo of a person on this site is a fabricated staff
                      member, and the FTC prices that at up to $53,088 per violation.
    STRIP EXIF        camera/GPS/software metadata removed. A generator tag or a
                      location