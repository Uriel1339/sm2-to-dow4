# List or extract entries from your own copy's paks, and decode the top mip of a texture.
#   py -3 sm2get.py list  <text in the entry name>
#   py -3 sm2get.py get   <text in the entry name> <output folder>
#   py -3 sm2get.py tex   <texture name> <output folder>        (needs Pillow)
import io, os, re, struct, sys, zipfile

PAKS = os.environ.get('SM2_PAKS', r'C:\Program Files (x86)\Steam\steamapps\common\Space Marine 2\client_pc\root\paks\client')


def entries():
  for root, _, files in os.walk(PAKS):
    for name in files:
      if name.endswith('.pak'):
        with zipfile.ZipFile(os.path.join(root, name)) as z:
          for info in z.infolist():
            yield z, info


def texture(name: str, out: str) -> None:
  from PIL import Image
  want = {f'pct/{name}.pct.resource': None, f'pct/{name}_1.pct_mip': None}
  for z, info in entries():
    if info.filename in want:
      want[info.filename] = z.read(info)
  desc, raw = want.values()
  if desc is None or raw is None:
    sys.exit(f'{name}: not found')
  text = desc.decode('utf-8', 'replace')
  fmt, w, h = (int(re.search(rf'\b{key}\s*[:=]\s*(\d+)', text).group(1)) for key in ('format', 'sx', 'sy'))
  dxgi = {36: 83, 51: 98, 52: 98}[fmt]                       # BC5, BC7, BC7
  head = b'DDS ' + struct.pack('<7I', 124, 0x81007, h, w, len(raw), 0, 1) + bytes(44)
  head += struct.pack('<2I4s5I', 32, 4, b'DX10', 0, 0, 0, 0, 0) + struct.pack('<5I', 0x1000, 0, 0, 0, 0)
  head += struct.pack('<5I', dxgi, 3, 0, 1, 0)
  Image.open(io.BytesIO(head + raw)).save(os.path.join(out, name + '.png'))
  print(name, 'format', fmt, w, 'x', h)


mode, text = sys.argv[1:3]
if mode == 'tex':
  os.makedirs(sys.argv[3], exist_ok=True)
  texture(text, sys.argv[3])
else:
  for z, info in entries():
    if text in info.filename:
      print(info.file_size, info.filename)
      if mode == 'get':
        z.extract(info, sys.argv[3])
