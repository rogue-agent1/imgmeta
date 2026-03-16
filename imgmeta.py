#!/usr/bin/env python3
"""imgmeta - Image metadata reader (no PIL needed)."""
import struct, argparse, os, sys, json

def read_png_info(path):
    with open(path, 'rb') as f:
        sig = f.read(8)
        if sig != b'\x89PNG\r\n\x1a\n': return None
        info = {'format': 'PNG'}
        while True:
            chunk = f.read(8)
            if len(chunk) < 8: break
            length, ctype = struct.unpack('>I4s', chunk)
            ctype = ctype.decode('ascii', errors='replace')
            data = f.read(length)
            f.read(4)  # CRC
            if ctype == 'IHDR' and len(data) >= 13:
                w, h, depth, color = struct.unpack('>IIBB', data[:10])
                info.update({'width': w, 'height': h, 'bit_depth': depth,
                            'color_type': {0:'Grayscale',2:'RGB',3:'Indexed',4:'Gray+Alpha',6:'RGBA'}.get(color, str(color))})
            elif ctype == 'tEXt':
                parts = data.split(b'\x00', 1)
                if len(parts) == 2:
                    info[parts[0].decode(errors='replace')] = parts[1].decode(errors='replace')
        return info

def read_jpeg_info(path):
    with open(path, 'rb') as f:
        if f.read(2) != b'\xff\xd8': return None
        info = {'format': 'JPEG'}
        while True:
            marker = f.read(2)
            if len(marker) < 2: break
            if marker[0] != 0xff: break
            if marker[1] == 0xd9: break  # EOI
            if marker[1] in (0xc0, 0xc2):  # SOF
                length = struct.unpack('>H', f.read(2))[0]
                data = f.read(length - 2)
                if len(data) >= 7:
                    precision, h, w, components = struct.unpack('>BHHB', data[:6])
                    info.update({'width': w, 'height': h, 'precision': precision, 'components': components})
                continue
            if marker[1] == 0xd8: continue  # SOI
            if 0xd0 <= marker[1] <= 0xd7: continue  # RST
            length = struct.unpack('>H', f.read(2))[0]
            f.seek(length - 2, 1)
        return info

def main():
    p = argparse.ArgumentParser(description='Image metadata reader')
    p.add_argument('files', nargs='+')
    p.add_argument('-j', '--json', action='store_true')
    args = p.parse_args()

    for path in args.files:
        size = os.path.getsize(path)
        ext = path.lower().rsplit('.', 1)[-1]
        
        info = None
        if ext == 'png': info = read_png_info(path)
        elif ext in ('jpg', 'jpeg'): info = read_jpeg_info(path)
        
        if not info:
            info = {'format': ext.upper(), 'note': 'basic metadata only'}
        
        info['file'] = path
        info['size'] = size
        
        def fmt_size(b):
            for u in ['B','KB','MB']:
                if b < 1024: return f"{b:.1f}{u}"
                b /= 1024
            return f"{b:.1f}GB"
        
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            print(f"  File:   {path}")
            print(f"  Format: {info.get('format', '?')}")
            if 'width' in info:
                print(f"  Size:   {info['width']}x{info['height']}")
            print(f"  Bytes:  {fmt_size(size)}")
            for k, v in info.items():
                if k not in ('file','format','width','height','size'):
                    print(f"  {k}: {v}")
            print()

if __name__ == '__main__':
    main()
