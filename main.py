"""Deliver the checked-in picture without changing its bytes."""
from base64 import b64decode as decode_payload
from binascii import Error as PayloadError
from os import environ as process_settings
from pathlib import Path as DiskPath
from sys import stderr as error_output
def unpack_picture() -> bytes:
    bundle_file = DiskPath(__file__).resolve().with_name("entry.png.b64")
    encoded_picture = bundle_file.read_bytes().strip()
    picture_data = decode_payload(encoded_picture, validate=True)
    png_signature = bytes((137, 80, 78, 71, 13, 10, 26, 10))
    if picture_data[:len(png_signature)] != png_signature:
        raise ValueError("Embedded data does not begin with a PNG header.")
    return picture_data
def publish_picture() -> None:
    picture_data = unpack_picture()
    configured_folder = process_settings.get("MAKEFUN_OUTPUT_DIR") or "/output"
    export_folder = DiskPath(configured_folder)
    export_folder.mkdir(parents=True, exist_ok=True)
    (export_folder / "entry.png").write_bytes(picture_data)
def execute() -> None:
    try:  # Keep operational failures concise for the caller.
        publish_picture()
    except (OSError, PayloadError, ValueError) as export_problem:
        print(f"PNG delivery could not complete: {export_problem}", file=error_output)
        raise SystemExit(1) from None
if __name__ == '__main__':
    execute()
