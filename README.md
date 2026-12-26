# Space Marine 2 parts on Dawn of War 4 units

How to take a helmet or pauldron from your own copy of Space Marine 2 (SM2) and put it on a Dawn of War 4 (DoW4) unit as an extra piece. It is written for modders who already use BepInEx 6 IL2CPP. No SM2 knowledge is assumed.

The short answer on LODs:

- SM2 characters have six levels, LOD0 to LOD5. Each is about half the one before.
- A plain marine is about 142,000 triangles at LOD0 without a gun. A DoW4 Intercessor with his gun is about 16,000.
- For one unit in the Army Painter, LOD0 is fine.
- For battles, start at LOD3. A single helmet or pad only reaches DoW4's own budget at LOD4 or LOD5.
- GPU cost in battle has not been measured.

Numbers are my own measurements unless a source is named. Anything I could not confirm is marked "unconfirmed" and listed again near the end.

## Rights

Extract from your own copy. The extracted parts belong to their owners and are not yours to redistribute. The SM2 EULA has a clause against extracting content, quoted in [narfman0's notes](https://github.com/narfman0/dow4-notes), and nothing here is permission from any rights holder. This repo holds no game files.

## Tools

| Need | Tool | State |
|---|---|---|
| Open the paks | Python `zipfile`, or any ZIP program | I used Python |
| Read `.tpl` models | My own Python reader, written from the format notes in Wildenhaus's [LibSaber](https://github.com/Wildenhaus/LibSaber) | Not published |
| Read `.tpl` models, ready made | Wildenhaus's [IndexV2](https://github.com/Wildenhaus/IndexV2), exports FBX and glTF | I have not used it. narfman0's notes say its last fix was for SM2 patch 10.2 and it may fail on patches 15 and 16. Unconfirmed |
| Read `.tpl` models from the command line | `tools/extractor` in MrProhaMaster's [Iron Hands Forge](https://github.com/MrProhaMaster/iron-hands-forge), exports skinned GLB | I have not used it. narfman0's notes say it reads patch 15 data |
| Sample marine without extraction | Saber's Mod Tools on Steam (app 3856330), `ModelConverter/PremadeTemplates/cc_sm_constructor_soldier.blend` | I have not used it. narfman0 counted triangles from it |
| Decode textures | Pillow | Script below |
| Bake ambient occlusion | Blender 5.2, Cycles, headless | Use 5.2. I baked these parts in 5.0.1, but 5.0 is buggy |
| Sculpt your own part | [Nomad Sculpt](https://nomadsculpt.com) | I have not used it. See [Sculpting your own part](#sculpting-your-own-part) |

## Finding a part

The paks are plain ZIP archives in `client_pc/root/paks/client`. Models are folders named `tpl/<name>.tpl/`. Textures are `pct/<name>_<mip>.pct_mip`, where mip 1 is the largest. Each texture has a small text descriptor, `pct/<name>.pct.resource`, in `resources.pak`.

This is [`sm2get.py`](sm2get.py) from this repo. Set `SM2_PAKS` if your game is not in Steam's default folder.

```python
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
```

```
py -3 -m pip install Pillow
py -3 sm2get.py list tpl/cc_sm_constructor_
py -3 sm2get.py get  tpl/cc_sm_constructor_soldier.tpl/ out
py -3 sm2get.py tex  ch_soldier_helmet_01    out
py -3 sm2get.py tex  ch_soldier_helmet_01_cc out
py -3 sm2get.py tex  ch_soldier_helmet_01_nm out
```

Player armour sits in class templates called constructors. Each one holds every armour piece that class can wear.

| Template `cc_sm_constructor_...` | Class |
|---|---|
| `soldier` | Tactical |
| `berserk` | Assault |
| `raider` | Vanguard |
| `tank` | Bulwark |
| `sniper` | Sniper |
| `support` | Heavy |
| `engineer` | Techmarine |
| `medic` | Apothecary |
| `victrix_guard` | Victrix Guard |

The Tactical one has a 21 MB `.tpl` header and 543 MB of `.tpl_data`, with 7,099 submeshes. The champion pack helmets I looked for were in the same base paks.

Two ways to find the piece inside a constructor:

- By object name. The `.geom_dbg` file lists node paths. The standard Tactical helmet is `soldier_helmet_01`, and its lower levels are `soldier_helmet_01_LOD1` to `soldier_helmet_01_LOD5`. Its lenses are `soldier_helmet_01_glass`.
- By material name. Each submesh carries one, for example `ch_soldier_helmet_01_mat0`. The part before `_mat0` is the texture name.

Take the undersuit neck seal with a helmet (`ch_undersuit_v2` on the Tactical). It closes the hole left at the collar when DoW4's head is hidden.

## Exporting the mesh

If you use IndexV2 or Iron Hands Forge, export glTF and skip to the next section.

If you write a reader, these details cost me time:

- Positions are 16-bit integers with a scale and offset per submesh. The normal is packed into the fourth value.
- Tangents are unsigned bytes: `x / 255 * 2 - 1`. I first read them as signed. The normal map direction then came out nearly random.
- UVs are 16-bit integers with a scale per submesh. They can run past 1 and wrap.
- Skinned vertices are 20 bytes with 16-bit joint indices, or 16 bytes with 8-bit ones.
- `.tpl_data` is stored uncompressed in the pak, so you can map it from disk instead of extracting it.
- Model space is right-handed, in metres, Y up, Z forward, with +X on the wearer's left. That matches glTF, so coordinates go into a GLB unchanged. Going straight to Unity, negate X, reverse the winding and flip the tangent sign.

Standalone props can have other axes. The loose shoulder pad `refrt_asn_spacemarine_armor_shoulder_01` has "up" on +X.

## Polygon budget

### LOD0 and the cutscene model

Two claims are going around: that LOD0 is a 160k marine with each level half the last, and that LOD0 is the cutscene model. Both are partly right.

I opened the gameplay and cutscene templates for Titus. The gameplay one, `cc_titus`, has LOD0 to LOD5. The cutscene one, `cine_titus`, has a single level. Every armour part in it has the same triangle count as LOD0 in the gameplay template. The heads differ slightly.

| Titus with helmet, no gun | LOD0 | LOD1 | LOD2 | LOD3 | LOD4 | LOD5 |
|---|---|---|---|---|---|---|
| `cc_titus` (gameplay) | 203,642 | 101,121 | 49,929 | 24,709 | 12,381 | 6,217 |
| `cine_titus` (cutscene) | 203,642 | none | none | none | none | none |

So the cutscene armour appears to be the LOD0 armour, and it also ships in the gameplay files. `cine_titus_assault`, `cine_titus_deathwatch` and `cine_story_companion1` have one level too. I don't know when SM2 draws LOD0 during play. Unconfirmed.

### SM2 against DoW4

| Whole model | LOD0 | LOD1 | LOD2 | LOD3 | LOD4 | LOD5 |
|---|---|---|---|---|---|---|
| Plain Tactical marine, no gun | 141,731 | 71,752 | 35,979 | 18,056 | 9,100 | 4,572 |
| The same with bolt rifle (narfman0) | 163,873 | 82,946 | 41,567 | 20,992 | 11,100 | 6,517 |
| DoW4 Intercessor with rifle (narfman0) | 15,781 | | | | | |

My row comes from the game's own files, using narfman0's list of parts. He counted the samples in Saber's Mod Tools and got 143,007 without the gun, within 1% of mine. The 160k figure is a marine with his rifle.

He also counted an ornate marine at 269,203, a DoW4 Bladeguard at 56,818 and a DoW4 Terminator Captain at 46,309. See his [triangle counts](https://github.com/narfman0/dow4-notes/blob/main/projects/dow4-tyranids/research/sm2-poly-counts.md).

These are the converted single parts, median per level:

| Part | LOD0 | LOD1 | LOD2 | LOD3 | LOD4 | LOD5 | DoW4 Intercessor's own |
|---|---|---|---|---|---|---|---|
| Helmet (67 parts) | 18,258 | 8,622 | 4,435 | 2,222 | 1,108 | 558 | 740 |
| Left pauldron (55) | 9,520 | 4,759 | 2,300 | 1,161 | 589 | 286 | 496 |
| Right pauldron (69) | 10,410 | 5,176 | 2,588 | 1,292 | 645 | 324 | 354 |
| All three | 38,188 | 18,557 | 9,323 | 4,675 | 2,342 | 1,168 | 1,590 |

Notes on that table:

- The last row adds the medians.
- Helmets range from 7,570 to 56,258 triangles at LOD0. Pads range from 1,634 to 35,842.
- LOD0 helmets include extra triangles from cutting along paint edges. The Tactical went from 16,864 to 18,820.
- 15 of the 124 pads were over 25,000 triangles, so their "LOD0" is a lower SM2 level.
- 8 pads and 3 helmets have back faces added, which doubles their count.
- 7 of the 191 parts do not halve cleanly. Check yours. One helmet with fur is still 34,997 triangles at LOD5.

### Which level to take

| Use | Level | Status |
|---|---|---|
| Army Painter, one unit on show | LOD0 | In use |
| Battle, usual zoom | LOD3 | Seen in game |
| Battle, zoomed out | LOD5 | Seen in game |

In the Painter, putting on one LOD0 helmet took 1.9 s the first time.

My battle tests used packs with all six levels. I plan to ship only LOD0, LOD3 and LOD5 to save space. That reduced set has not been tested in game.

A typical LOD0 helmet has more triangles than the whole Intercessor. DoW4 also keeps LOD0 out of ordinary battles: at model quality High I read LOD0 as not allowed, with a cap of 3 units, and the infantry textures it baked were for LOD3. Zoomed out, units went to LOD5.

Use SM2's own levels before you decimate anything. They share the UV layout of LOD0 closely enough to reuse its maps.

### Frame cost

I have CPU numbers for my own script only. They come from a single-player skirmish on one PC with an RTX 4090. The packs had all six levels, and each piece followed its unit's level.

| Units / pieces | Script time per frame | Worst frame |
|---|---|---|
| 5 / 15 | 0.021 ms | 0.20 ms |
| 9 / 27 | 0.022 ms | 0.24 ms |
| 12 / 36 | 0.035 ms | 0.33 ms |
| 12 / 36, over 192 s with new units and paint baking | 0.041 ms | 37.85 ms |
| Zooming, levels changing | 0.066 ms | 22.9 ms |

Baking the paint costs 21 to 173 ms per piece, once.

What I don't have:

- GPU cost. The game was capped at 60 fps, and the frame stayed at 16.67 ms with pieces on or off.
- Anything above 12 units with pieces.
- Results on a slower graphics card.
- Graphics memory per piece.
- A side by side look at the levels from the battle camera.

If you can measure any of these, please post the numbers with your card, resolution and unit count.

## Cleaning and scaling

SM2's marine is close to DoW4's in size, but the helmets need to grow.

**Helmets.** Use one uniform scale. I matched the shell's width to the Intercessor helmet's 0.360 m, measured from the 2nd to the 98th percentile so spikes don't count. The standard Mk X helmets came out at 1.20 to 1.22, and the Mk VIII at 1.12. Set the bottom of the shell on the bottom of the old helmet and centre it front to back.

Don't fit each helmet by its own width if you convert a set. Hoods are wider than heads and came out up to 18% too small. Slim masks came out 11% too big. One scale of about 1.21 for all of them should fix that, but I have not tested it in game.

**Pauldrons.** Use one uniform scale here too. Measure the largest connected piece of the pad, not the ropes and scrolls on it. Match its height and front to back depth to the unit's own pad, then line up the outer sides. One Assault pad needed 1.33. SM2 pads are deeper than DoW4's, so the inner edge reaches 0.18 to 0.38 m further in. Check it against the collar.

**Cleanup.**

- Drop collision (`_cdt`) and cloth simulation (`_SIM`) objects.
- Open cloth such as hoods needs back faces.
- Open-faced helmets need a DoW4 head under them.

## UVs and textures

SM2 armour textures are 2048 x 2048. The marine sets I used have these maps:

| Texture | Contents |
|---|---|
| `<name>` | Albedo. BC7 |
| `<name>_nm` | Normal, two channels. BC5 |
| `<name>_cc` | Colour mask. R is painted armour, B is trim and emblems |
| `<name>_spec` | R is metalness. narfman0's notes give G as roughness on Tyranids. I didn't use it |

DoW4 does not want a finished albedo. The Army Painter paints by material type, so the main job is to say which texel is which material.

1. Fold UVs that run past 1 back into range. Give mirrored halves their own texels if they should take different paint.
2. Repack the islands into one square map. I used 1024 for helmets and 2048 for pads.
3. Build the material map from `_cc`, the metalness and the albedo:
   - `_cc` R above about 0.25: painted armour, `painted_metal_1` on a helmet and `painted_metal_2` on a left pad.
   - `_cc` B: trim, `painted_metal_3` or `painted_metal_4`.
   - Not painted: `metal_1` for light metal, `metal_2` for dark.
   - Lenses `glass_1`, neck seal `rubber_1`, hoods `cloth_1`.
4. Fill small unpainted spots inside painted areas. SM2 cuts battle damage into the paint mask, and DoW4 adds its own wear.
5. Give each small connected piece (skull, laurel, stud) one material, the one that covers most of it.
6. Convert the normal map. SM2's green points down the image. The pack wants green up. Invert green if you keep SM2's UVs. If you flip the image and the UVs together, leave green alone. Rebuild blue from red and green.
7. Bake ambient occlusion from the mesh. I used Cycles, 64 samples and a 4 to 5 cm ray.
8. Make a curvature map from the mesh: 128 is flat, raised edges go up, nothing goes below 128. In the game's own packs, 95% of the map stays under about 175.

DoW4's painting picks a material per triangle. Cut triangles along the material borders on LOD0, or the edges come out jagged.

## Sculpting your own part

You don't have to start from an SM2 part. You can sculpt a separate helmet, pad or ornament, and it goes through the same pack format. You also don't need ZBrush: Nomad Sculpt has the remesh, decimate, UV and bake tools for this.

I have not made a part in Nomad yet. The Nomad steps come from its manual ([files](https://nomadsculpt.com/manual/files), [topology](https://nomadsculpt.com/manual/topology)). The sizes and pack rules are the ones I use for the SM2 parts.

1. **Bring in a reference.** Import the DoW4 helmet or pad you want to replace, as GLB or OBJ, and sculpt around it. Remove it before you export.
2. **Keep pieces separate.** Make the shell, trim, lenses and ornaments their own objects. Each one can then get one material.
3. **Sculpt.** Voxel remesh while the shape is still changing. Leave UVs for the end.
4. **Make the low version.** Clone the sculpt and run Decimate on the clone. The Quad Remesher is an alternative, but it is a paid extra on some platforms.
5. **Unwrap the low version.** Join the clone's pieces first so they share one UV map. Nomad has two unwrap methods, UVAtlas and BFF.
6. **Bake the detail.** Use Bake to Texture on the low version with the high one as the source. You need the Normal map. Check that its green points up.
7. **Make the material map.** Paint every piece in the exact flat colour from the [table below](#pack-format) and bake Color. The bake can blend colours at the borders, so set each pixel to the nearest colour in the table afterwards.
8. **Export GLB** and finish in Blender 5.2.

Triangle targets for the low version:

| Part | Army Painter only | DoW4 Intercessor's own |
|---|---|---|
| Helmet | up to about 18,000 | 740 |
| Left pauldron | up to about 9,500 | 496 |
| Right pauldron | up to about 10,400 | 354 |

The middle column is the median SM2 part at LOD0, which works for one unit on show. For battles, aim near the last column.

What is left for Blender:

- **Scale.** Nomad's manual doesn't give its units. Scale the part in Blender: an Intercessor helmet shell is 0.360 m wide.
- **Ambient occlusion and curvature.** Ambient occlusion isn't among Nomad's bake maps. Make both as in steps 7 and 8 above.
- **Bones.** The manual doesn't mention skinning. A helmet needs full weight on `head_JNT`. A pauldron needs no weights.

A part you sculpted from scratch contains no game files, so you can share the mesh. Don't leave the imported reference in it.

## Pack format

This is the format [DoW4 Armoury](https://github.com/Uriel1339/dow4-armoury) reads. Any loader of your own can use it.

```
BepInEx/plugins/DoW4.Armoury/parts/my-helmet/
  part.json
  LOD0.glb ... LOD5.glb
  materials.png
  normal.png
  ao.png
  curvature.png
```

Armoury 0.4.6 reads only `LOD0.glb`. All maps are square and the size `map_size` says. The GLB has float positions, normals, tangents and UVs, plus joints and weights for a skinned piece. Node transforms are ignored.

A helmet, skinned to the unit's bones:

```json
{
  "id": "my-helmet",
  "name": "My helmet",
  "group": "My parts",
  "mount": "skin",
  "replaces": "head,helmet,sergeant_head,sergeant_helmet,head_sergeant,hood",
  "units": ["spm_intercessor", "spm_bladeguard"],
  "skin": {
    "joints": ["head_JNT", "spline03_JNT"],
    "bindposes": [["16 numbers, row by row"], ["16 numbers, row by row"]],
    "place_on": "spline03_JNT",
    "place_on_not": ["spm_terminator", "spm_terminatorcpt"]
  },
  "map_size": 1024
}
```

A left pauldron, fixed to one bone:

```json
{
  "id": "my-pad-left",
  "name": "My left pad",
  "group": "My parts",
  "mount": "pauldron-l",
  "replaces": "shoulder_left",
  "fits_m": [0.373, 0.449, 0.572],
  "own_materials": ["painted_metal_3"],
  "map_size": 2048
}
```

`fits_m` is the size of the pad it was made to replace, so other units can scale it. `own_materials` keeps an emblem's paint separate from the pad under it.

`materials.png` uses exact flat colours, with no smoothing between them. Black means no material.

| Colour | Material | Colour | Material |
|---|---|---|---|
| `FF0000` | `painted_metal_1` | `FFFF00` | `glass_1` |
| `00FF00` | `painted_metal_2` | `202060` | `rubber_1` |
| `0000FF` | `painted_metal_3` | `FF00FF` | `cloth_1` |
| `FF0080` | `painted_metal_4` | `800080` | `cloth_2` |
| `808080` | `metal_1` | `00FFFF` | `leather_1` |
| `404040` | `metal_2` | `008080` | `leather_2` |
| `FFC000` | `metal_4` | `FF8000` | `parchment` |

The full list is in `Pack.cs` in the Armoury repo.

## Mounting on the unit's bones

**Pauldrons** are plain `MeshRenderer` objects parented to `L_shoulderpauldron_JNT` or `R_shoulderpauldron_JNT`. Put the piece where the hidden pad's centre was, stored in the bone's own axes. It then follows every animation.

**Helmets** are `SkinnedMeshRenderer` objects. Give every vertex full weight on `head_JNT`. Set `bones` to the unit's own transforms, found by name, and `rootBone` to `Hip_JNT`. Keep the object beside the model, not under it, or the game may treat it as part of the unit.

Heads sit at different heights on different units. Bladeguard, Eliminator, Eradicator and Chaplain heads are 7 to 8.5 cm lower over the chest than the Intercessor's. To correct for that, place the helmet relative to the chest bone (A) and let it turn with the head bone (J):

```
L       = targetBind(A) * inverse(targetBind(J))
bind(J) = inverse(L) * sourceBind(A)
```

Skip this for Terminators. The head bone's own place works better there.

Measure in the unit's default pose, never in the animation that happens to be playing.

### Battle models

Armoury 0.4.6 shows pieces in the Army Painter only. Battle support is in testing. These findings come from that work:

- Battle models have no separate bone objects for the head or shoulders. The model has to be de-optimised and optimised again with those bones exposed, through `AnimatorUtility`. That took 0.6 to 2 ms per model, once.
- Each level of detail is a separate mesh with its own UV layout. A hide rule based on LOD0's UVs does not work on LOD3.
- Patch `ModelLODController.Rebind` to follow level changes.
- Units are pooled. Remove your pieces when a model is released.

## Hiding the part being replaced

Without this, the old helmet pokes through the new one.

DoW4's part mask (`APid`) gives the body part in red and the material type in green, per texel. The unit type's `BodyPartMapping` turns the number into a name such as `helmet` or `shoulder_left`.

1. Copy the unit's mesh. Leave the game's own mesh alone.
2. For each triangle, read the part mask at the centre of its UVs.
3. If the part is on your `replaces` list, collapse the triangle: point all three indices at one vertex. The vertices and skinning stay valid.
4. Put the copy on the renderer. Give the original back when the piece comes off.

Most of the game's meshes are not readable from the CPU. `Object.Instantiate` still copies them. Read and write the copy's index buffer on the GPU with `GetIndexBuffer`.

Remake's Rem-Forge also changes the head mesh. If a player has both mods, trim Rem-Forge's copy in place instead of replacing it.

## Matching the light and wear

If your part looks darker and greyer than the armour, check these two. SW.RC reported it on the SM2 helmets.

**Light.** The Army Painter lights units on rendering layer 512. A new renderer starts on layer 1, so the key lights miss it. Copy the settings from the unit's own renderer:

```csharp
piece.renderingLayerMask = body.renderingLayerMask;
piece.lightProbeUsage = body.lightProbeUsage;
piece.reflectionProbeUsage = body.reflectionProbeUsage;
piece.probeAnchor = body.probeAnchor;
piece.receiveShadows = body.receiveShadows;
```

Start from a copy of the unit's own material too, and swap in your textures. The game's shader then draws the piece like the rest of the unit.

**Wear.** The scheme's dirt and edge wear read a wear map (`APmaskA`) through thresholds. A generated map has different values, so the layers cover the wrong share of the piece. Match the histogram of each material to the unit part it copies paint from. What worked was edge wear placed by curvature, and dirt and grime placed by ambient occlusion. After both fixes, average baked colours were within 2 to 4 (out of 255) of the unit's.

## Failed attempts

| Attempt | Result | Fix |
|---|---|---|
| Kept SM2's X axis in Unity | All 45 helmets in my first batch were mirrored. It only showed on one-sided details | Negate X and reverse the winding |
| Curvature from the normal map | The pad came out far too dark | Curvature from the mesh |
| Fitted pads to the bounding box | Ropes and scrolls threw off the size, and pads were tall, flat and stretched | One scale from the main shell |
| Paint threshold of 0.5 | Grey blobs across painted armour | 0.25, plus filling small holes |
| Material chosen per texel only | One laurel had three paint areas | One material per connected piece |
| Matched wear by value alone | Brown tops on helmets | Dirt placed by ambient occlusion |
| Alpha cutout on DoW4's unit shader | Plumes drew as solid cards. The shader has no such variant | Copy a loaded `DoW/Environment` material that already uses alpha test |
| Read the part mask during battle load | An 11.8 second stall | Wait for 30 smooth frames, and cap the read at 1024 texels |
| Loaded every pack when the Painter opened | A 20 second freeze | Read only `part.json`, and load a pack when it is picked |

## Unconfirmed

- When SM2 draws LOD0 outside cutscenes.
- GPU cost, graphics memory and results on other hardware.
- A pack with only LOD0, LOD3 and LOD5 in a DoW4 battle.
- Hiding the stock head in battle. The latest fix has not been seen in game.
- Pieces in a real multiplayer match.
- Any faction but Space Marines in battle.
- IndexV2, Iron Hands Forge and the Mod Tools samples. I have not run them.
- The Nomad Sculpt steps. They come from its manual, and no part has gone through them yet.
- The rifle and DoW4 whole-unit counts. They are narfman0's, not mine.

## Credits

- Wildenhaus: LibSaber's format notes. No code was taken from it.
- narfman0: triangle counts, the marine part list and tool research in [dow4-notes](https://github.com/narfman0/dow4-notes).
- MrProhaMaster: Iron Hands Forge.
- SW.RC: the lighting and wear report.
- DblArchangel: the idea for the Nomad Sculpt section.
- Remake: Rem-Forge.
- BepInEx, HarmonyX, Il2CppInterop, Blender and Pillow.

## License and credit

Code is [MIT](LICENSE); text and images made for this project are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Use it, change it and ship it in your own mod, and credit **Andreas "Uriel1339" Lopez** (https://dow4painter.com).
[NOTICE.md](NOTICE.md) has the details and what the license doesn't cover.

Written by Andreas "Uriel1339" Lopez, with help from Claude (AI). This is a fan project, not made or endorsed by KING Art Games, Deep Silver, Saber Interactive, Focus Entertainment or Games Workshop.
