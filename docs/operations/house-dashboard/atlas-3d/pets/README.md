# Mochi and Chance

One rigged model per animal, built the way film creatures are: bones, muscles hung between them, skin that slides over both, then a groom. A pose is a small JSON file, so a new spot in the house needs a new pose and never a new sculpture. The page gets a light version, under 9,000 triangles in each pose, wearing a picture baked from the full groom.

Everything runs in Blender as a Python module, on pod153's GPU. `sh fetch.sh` gets the anatomy the models are built on, once. `sh remote.sh SCRIPT …` copies this folder over, runs the script there and brings back `out/`, `live/` and `poses/`. It borrows the room bakes' Python in `~/scratch/atlas-bake/venv`, which has `bpy`, `scipy` and `pillow`.

## Posing one for a new spot

1. Write `poses/WHO-WHERE.json`, starting from the nearest one there is. `mochi-sit`, `chance-sit` and `chance-floor` are general; the other two were matched to photos.
2. Finish it one of two ways. By hand, get roughly close and list in `lands` the parts that should touch down; `sh remote.sh land.py NAME` bends the legs until they do. From a photo, write `fits/NAME.json` and run `sh remote.sh fit.py NAME`.
3. Look at it: `sh remote.sh picture.py NAME --layers skin --views quarter,left,top` takes seconds, and `--layers fur` shows the full coat. Pictures land in `out/`.
4. Give it a `room` and a `place`, run `sh remote.sh ship.py`, and copy `live/*.glb`, `live/*.webp` and `live/pets.json` to `dist/pets/`.

Joint angles are degrees from standing, three to a joint; the top of `pose.py` says what each one does. At the joints of a leg, a positive bend swings what is below the joint forward, so an elbow folds with + and a knee with −. For the tail, − lifts. Every joint stops where a real one would.

| Key                           | Meaning                                                                                                                                           |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| `room`, `place`               | The room's id, and the spot in plan inches: `x`, `z`, `up` (height of the surface at that point), `turn` and `tilt` in degrees                    |
| `rests_on`                    | Surfaces as [point, normal] in metres, in the spot's own frame: right, back, up. The body flattens against them. The first one catches the shadow |
| `sink`                        | How far the body presses into something soft, in metres                                                                                           |
| `lying`, `turn`, `at`, `size` | Which side it lies on, how the whole body is turned, where the pelvis is, and its scale                                                           |
| `look`                        | `eyes` 0 open to 1 shut. Chance: `flip_L`, `flip_R` 0 hanging to 1 turned inside out. Mochi: `ear_L`, `ear_R`                                     |
| `lands`                       | For `land.py`: the joints whose parts must touch the first surface. Without a side, `femur` means both                                            |

`up` has to clear the highest part of the cushion the animal covers, not the seam beside it, or the animal and its shadow sink out of sight.

A `fits` file holds what was measured in a photo: known corners of the furniture with their pixels, which give the camera, and the pixels of the nose, eyes, joints and tail. The solver bends the joints until those points line up, the body rests on its surfaces and nothing is overturned. Photos are private and stay out of the repository.

## What does what

| File                      | Part                                                                                                           |
| ------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `anatomy.py`              | Bones and joints, muscles that thicken as they shorten, how skin is shared among joints                        |
| `shape.py`, `sculpt.py`   | What makes each of them himself: Mochi's build over the scanned cat; Chance's own head and heavier body        |
| `pose.py`                 | Joint limits, posing, and solving a pose from a photo                                                          |
| `tissue.py`, `body.py`    | Skin settling over muscle, against itself and onto furniture; `body.py` puts an animal together                |
| `coat.py`, `groom.py`     | Color, length and lie of the hair at every point, then the hairs                                               |
| `eyes.py`, `collar.py`    | Eyes; Chance's collar                                                                                          |
| `texture.py`              | Bakes 520,000 hairs into one 1024-pixel picture per animal. Run it for each again after changing shape or coat |
| `live.py`, `ship.py`      | The light version of a pose with loose tufts along its outline, and the files the page loads                   |
| `picture.py`, `studio.py` | Renders of any pose as bones, muscle, skin or fur                                                              |

## What the page loads

`pets.json` maps each pose to its room. `NAME.glb` is already in place in the house, in metres, and holds two meshes. `pet-NAME` wears `WHO.webp`, shared by every pose of that animal, multiplied by its vertex colors, which hold only the shade it casts on itself. `shade-NAME` is the shadow under it, black with its strength in the alpha of the vertex colors. No skeleton reaches the browser: the pets hold still, and skinning on the phone could not settle flesh against a cushion.

## Credits

The anatomy comes from [Vet Atlas](https://github.com/Ketbome/vet-atlas), which assembled it from the works below. All were changed here: cut into joints, reshaped, reposed and simplified. The bones of Chance's front paws are licensed for non-commercial use only; they shape the rig and are not in the files the page loads.

- [Cat Model](https://sketchfab.com/3d-models/cat-model-f79fccece2d2403586ac7407c4fe582b) and [Canine Model](https://sketchfab.com/3d-models/canine-model-5e9bd77e509c4b58aebab6385feae68c) by Lova Dahn, CC BY 4.0
- [Feline Skeleton Dec](https://sketchfab.com/3d-models/feline-skeleton-dec-a5d0bb8f55dc4f49b103cd20d65e0b17) and [Feline Ecorche Dec](https://sketchfab.com/3d-models/feline-ecorche-dec-4c08824eb4914ff4b6e71b4dc2ba080e) by westerly, CC BY 4.0
- [3D Dog Bone Project](https://sketchfab.com/3d-models/3d-dog-bone-project-partial-dog-skeleton-65a6c5db1c4c477aba475af5d86d59a5), Massey University, CC BY-SA 4.0
- [Greyhound pelvic limb CT](https://figshare.com/articles/dataset/greyhound_pelvic_limb_CT_scan/7240520) and [hindlimb anatomy](https://doi.org/10.6084/m9.figshare.7240529.v2), John Hutchinson, Royal Veterinary College, CC BY 4.0
- [Front leg of a dog](https://zenodo.org/records/21487908), Scan the World, CC BY-NC-SA 4.0
- [Edna Lawrence Nature Lab](https://sketchfab.com/risdnaturelab), Rhode Island School of Design, CC BY 4.0
- Muscles sculpted for Vet Atlas by its contributors, CC BY-SA 4.0
