"""Flight props shared by the 80-unit cast. Detailed mounts live in flight.py."""
from PIL import Image
from flight import mount


def draw(look, frame):
    """Sample the same mount and clock on the chunky character's coarser grid."""
    picture = mount(look, frame, 36).resize((144, 96), Image.Resampling.NEAREST)
    return {(i % 144 - 38, i // 144): c for i, c in enumerate(picture.getdata()) if c[3]}
