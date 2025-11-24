
import os
import argparse
from PIL import Image, UnidentifiedImageError

SUPPORTED_EXT = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp', '.tiff'}

def is_image_file(p: str):
    return os.path.splitext(p)[1].lower() in SUPPORTED_EXT

def process_file(path, out_dir, width, height, fmt, keep_aspect, quality, overwrite):
    try:
        with Image.open(path) as im:
            orig_mode = im.mode
            orig_size = im.size
            if keep_aspect:
                im_copy = im.copy()
                im_copy.thumbnail((width, height))
                resized = im_copy
            else:
                resized = im.resize((width, height), Image.LANCZOS)
            save_kwargs = {}
            ext = fmt.lower().replace('.', '')
            if ext in ('jpeg','jpg') and resized.mode in ("RGBA", "LA"):
                background = Image.new("RGB", resized.size, (255,255,255))
                background.paste(resized, mask=resized.split()[-1])
                resized = background

            if ext in ('jpeg','jpg'):
                save_kwargs['quality'] = quality
                try:
                    save_kwargs['optimize'] = True
                except Exception:
                    pass

            base_name = os.path.splitext(os.path.basename(path))[0]
            out_name = f"{base_name}.{ext}"
            out_path = os.path.join(out_dir, out_name)
            if os.path.exists(out_path) and not overwrite:
                return (path, False, f"Skipped (exists): {out_path}")
            resized.save(out_path, fmt.upper(), **save_kwargs)
            return (path, True, f"Saved -> {out_path} (from {orig_size} to {resized.size}, mode {orig_mode})")
    except UnidentifiedImageError:
        return (path, False, "UnidentifiedImageError: not an image or corrupted")
    except Exception as e:
        return (path, False, f"Error: {e}")

def gather_files(input_dir, recursive):
    files = []
    if recursive:
        for root, dirs, filenames in os.walk(input_dir):
            for fn in filenames:
                full = os.path.join(root, fn)
                if is_image_file(full):
                    files.append(full)
    else:
        for fn in os.listdir(input_dir):
            full = os.path.join(input_dir, fn)
            if os.path.isfile(full) and is_image_file(full):
                files.append(full)
    return sorted(files)

def main():
    parser = argparse.ArgumentParser(description="Batch image resizer and converter (Pillow)")
    parser.add_argument('--input', '-i', required=True, help="Input folder containing images")
    parser.add_argument('--output', '-o', required=True, help="Output folder to save resized images")
    parser.add_argument('--width', '-W', type=int, default=800, help="Target width in pixels (default 800)")
    parser.add_argument('--height', '-H', type=int, default=600, help="Target height in pixels (default 600)")
    parser.add_argument('--format', '-f', default='png', help="Output image format/extension (png,jpeg,webp,etc.)")
    parser.add_argument('--keep-aspect', action='store_true', help="Maintain aspect ratio (no distortion)")
    parser.add_argument('--recursive', action='store_true', help="Search input folder recursively for images")
    parser.add_argument('--quality', type=int, default=90, help="Quality for lossy formats (1-100), default 90")
    parser.add_argument('--overwrite', action='store_true', help="Overwrite existing files in output folder")
    args = parser.parse_args()

    input_dir = args.input
    output_dir = args.output
    width = args.width
    height = args.height
    fmt = args.format
    keep_aspect = args.keep_aspect
    recursive = args.recursive
    quality = args.quality
    overwrite = args.overwrite

    if not os.path.isdir(input_dir):
        print(f"Input folder not found: {input_dir}")
        return
    os.makedirs(output_dir, exist_ok=True)

    files = gather_files(input_dir, recursive)
    if not files:
        print("No images found in input folder.")
        return
    print(f"Found {len(files)} image(s). Starting processing...")
    success = 0
    failed = 0
    for p in files:
        path, ok, msg = process_file(p, output_dir, width, height, fmt, keep_aspect, quality, overwrite)
        if ok:
            success += 1
            print(f"[OK]  {msg}")
        else:
            failed += 1
            print(f"[ERR] {msg} ({path})")
    print("="*40)
    print(f"Done. Success: {success}, Failed/Skipped: {failed}")

if __name__ == '__main__':
    main()
