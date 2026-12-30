# Mochi and Chance

One rigged model per animal, built the way film creatures are: bones, muscles hung between them, skin that slides over both, then a groom. A pose is a small JSON file, so a new spot in the house needs a new pose and never a new sculpture. Each animal has a full-resolution master, and everything the page shows is derived from it.

Everything runs in Blender as a Python module, on pod153's GPU. `sh fetch.sh` gets the anatomy the models are built on, once. `sh remote.sh SCRIPT …` copies this folder over, runs the script there and brings back `out/`, `live/` and `poses/`. Its Python packages are the room bakes', from `../uv.lock`.

## Masters

A master is one animal at full resolution: `WHO.pickle` (his skin, rig, bones and muscles), `WHO-hair.npz` (all 1,200,000 hairs, combed and colored), `WHO-coat.png` and `WHO-relief.png` (the groom painted into two pictures, its color at 4096 pixels wide and how high it stands at 2048) and `WHO.blend`, which opens in Blender with the hair on and the bones and muscles hidden. Edit the scripts, not the `.blend`; it is written fresh every time.

They are too large for git. They live beside the photos, in `.amp/in/atlas3d/pets/` of the main checkout on pod042, and `/master/` is git-ignored here. To rebuild everything from nothing:

```sh
sh fetch.sh                                       # the anatomy, once
sh remote.sh master.py mochi                      # then chance
sh remote.sh texture.py mochi                     # then chance: the light skin and coat the page uses
sh remote.sh ship.py                              # every pose that has a room, into live/
sh remote.sh masters ~/code/ansiblonomicon/.amp/in/atlas3d/pets
```

Run `master.py` and `texture.py` again after any change to shape or coat. A new pose needs only `ship.py`. For a heavier or lighter page version, pass `texture.py` another `--skin` (triangles), `--size` or `--relief` (pixels), or change `TUFTS` or, for the far version, `far`'s `count` in `live.py`; the masters stay as they are.

## Posing one for a new spot

1. Write `poses/WHO-WHERE.json`, starting from the nearest one there is. `mochi-sit`, `chance-sit` and `chance-floor` are general. Chance lies on his side in `chance-couch` and sits up in `chance-door`. Mochi curls up in `mochi-armchair` and looks up from the shelf under his feeder in `mochi-cubby`.
2. Finish it one of two ways. By hand, get roughly close and list in `lands` the parts that should touch down; `sh remote.sh land.py NAME` bends the legs until they do. From a photo, write `fits/NAME.json` and run `sh remote.sh fit.py NAME`.
3. Check the bends before the coat hides them: `sh remote.sh picture.py NAME --layers skin --views quarter,left,top`. Look along the floor for lifted wrists and tails, then down at the knees. The camera sees through back cushions. Check the gaze with `--layers fur --views front,face` or `--views seat,photo` for a pose fitted to furniture. Pictures land in `out/`.
4. Give it a `room` and a `place`, run `sh remote.sh ship.py`, and copy `live/*.glb`, `live/*.webp` and `live/pets.json` to `dist/pets/`.

Joint angles are degrees from standing, three to a joint; the top of `pose.py` says what each one does. At the joints of a leg, a positive bend swings what is below the joint forward, so an elbow folds with + and a knee with −. For the tail, − lifts. Every joint stops where a real one would.

| Key                           | Meaning                                                                                                                                                                                       |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `room`, `place`               | The room's id, and the spot in plan inches: `x`, `z`, `up` (height of the surface at that point), `turn` and `tilt` in degrees                                                                |
| `rests_on`                    | Surfaces as [point, normal] in metres, in the spot's own frame: right, back, up. The body flattens against them. The first one catches the shadow                                             |
| `shadow_bounds`               | For a small cushion like the cubby's, give the shadow's two ranges in metres along the first surface, measured from its point. Otherwise the shadow extends past the animal.                  |
| `sink`                        | How far the body presses into something soft, in metres                                                                                                                                       |
| `lying`, `turn`, `at`, `size` | Which side it lies on, how the whole body is turned, where the pelvis is, and its scale                                                                                                       |
| `look`                        | `eyes` 0 open to 1 shut. `gaze` aims both eyes in degrees relative to the head: [left, up]. Mochi: `ear_L`, `ear_R`. Chance: `ears` 0 hanging to 1 pricked at the roots; the flaps still hang |
| `lands`                       | For `land.py`: the parts that touch the first surface. Without a side, `femur` means both. Add `tail` to settle all three tail bends while keeping the sideways curl                          |

`up` has to clear the highest part of the cushion the animal covers, not the seam beside it, or the animal and its shadow sink out of sight.

A `fits` file holds what was measured in a photo: known corners of the furniture with their pixels, which give the camera, and the pixels of the nose, eyes, joints and tail. The solver bends the joints until those points line up, the body rests on its surfaces and nothing is overturned. Photos are private and stay out of the repository.

## Chance's proportions

At the 0.92 scale used on the couch and at the door, Chance stands about 15½ inches at the shoulder and measures 20 inches from shoulder to tail. His standing skin measures 24.8 inches around the chest and 22.9 around the middle, under the coat. Those are deliberately smaller than the 27 and 26 inches on the tape: matching both girths filled in the tuck behind his ribs and made him look too heavy. Adjust the trunk in `sculpt.py` rather than scaling his bones to change his build.

`BACK`, `NECK` and `TAIL` in `anatomy.py` are how much longer he is than the scanned greyhound. From collar to tail he is about 2 inches short, because a neck long enough to close that gap looks too long; `sits` in `collar.py` is how far up the neck the strap rides. After a change to his build, run `land.py` again on the poses with `lands`.

His eyes are cut by `lids` in `sculpt.py`: a hollow under the brow, a rolled rim, a fold above it and a trough running down from the inner corner, where the hair thins over darker skin.

## What does what

| File                      | Part                                                                                                                                                                                                                                              |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `anatomy.py`              | Bones and joints, muscles that thicken as they shorten, how skin is shared among joints                                                                                                                                                           |
| `shape.py`, `sculpt.py`   | What makes each of them himself: Mochi's build over the scanned cat; Chance's own head, ears, feet and torso                                                                                                                                      |
| `pose.py`                 | Joint limits, posing, and solving a pose from a photo                                                                                                                                                                                             |
| `tissue.py`, `body.py`    | Skin settling over muscle, against itself and onto furniture; `body.py` puts an animal together                                                                                                                                                   |
| `coat.py`, `groom.py`     | Color, length and lie of the hair at every point, then the hairs                                                                                                                                                                                  |
| `eyes.py`, `collar.py`    | Eyes; their collars, fitted to the neck in each pose, with the coat pressed flat under them. Chance's is tooled leather, painted by `leather` into the top strip of his pictures. Mochi's tag hangs as low as his chest and what he lies on allow |
| `master.py`               | The full-resolution master                                                                                                                                                                                                                        |
| `texture.py`              | Derives the page's animal from the master: a light skin, a 4096-pixel picture of the groom's color and a 2048-pixel one of how high the hair stands                                                                                               |
| `live.py`, `ship.py`      | The page's versions of a pose, full with loose tufts of hair and far without, and the files the page loads                                                                                                                                        |
| `picture.py`, `studio.py` | Renders of any pose as bones, muscle, skin or fur                                                                                                                                                                                                 |

## What the page loads

`pets.json` maps each pose to its room. A pose has two files, both already in place in the house, in metres: `NAME.glb` for when its room is open, and `NAME.far.glb`, about one fiftieth of the triangles, for when he is a few dozen pixels tall. Each holds two meshes. `pet-NAME` wears `WHO.webp`, shared by every pose of that animal. `shade-NAME` is the shadow under it, black with its strength in the alpha of the vertex colors. No skeleton reaches the browser: the pets hold still, and skinning on the phone could not settle flesh against a cushion.

`pets.js` draws a pet with its own shader, `FUR`, from what the mesh and pictures carry:

- `WHO-relief.webp` is how high the hair stands against the hair around it, grey where it is level. It bends the light over each wisp and darkens the partings.
- `_FLOW` is which way the hair lies at a vertex, so sheen runs across the strands. Its length is 0 on bare skin, and its fourth number is how wet or polished that is: 1 for eyes, less for nose, claws and collar.
- `COLOR_0` holds the shade the animal casts on itself. Eyes, claws, whiskers, buckles and Mochi's collar carry their own color there and read a white strip of the picture. Chance's strap and its loose end have their own patches beside that strip, with the grain in the relief picture.
- A tuft is one triangle that the shader cuts into strands. An alpha of 0 marks it, with how far across it a point is in green and how far up in blue.

`pack.mjs` samples the baked light on furniture within 2.5 feet of the animal, once around the whole body and again around the open eyes. `kindle` mixes those samples as lamps change. The face can catch light from the landing while the rest of Mochi stays in the dark inside his cubby. Closed eyes leave no corneas to sample, so the whole pose uses the body light.

The far mesh reaches out past the middle of the coat to fill the outline left by the missing tufts. Check both exports against the furniture after posing: the pads should touch the first surface and the shadow should stop at the cushion edge. For the eyes, `gaze` points from the bridge of the nose toward a shared target 75 cm away. Check the lid opening from the front and the side.

| File                     | Animal, triangles | Shadow, triangles | Size    |
| ------------------------ | ----------------- | ----------------- | ------- |
| `chance-couch.glb`       | 186,348           | 15,888            | 8.3 MB  |
| `chance-couch.far.glb`   | 3,066             | 211               | 104 KB  |
| `chance-door.glb`        | 193,644           | 7,202             | 8.3 MB  |
| `chance-door.far.glb`    | 3,290             | 101               | 107 KB  |
| `mochi-armchair.glb`     | 144,060           | 16,682            | 9.8 MB  |
| `mochi-armchair.far.glb` | 3,484             | 223               | 124 KB  |
| `mochi-cubby.glb`        | 144,060           | 27,018            | 10.1 MB |
| `mochi-cubby.far.glb`    | 3,484             | 332               | 128 KB  |

The pictures are 3.2 MB and 601 KB for Chance, 1.6 MB and 414 KB for Mochi. They are downloaded once per animal, and an animal's two take about 110 MB of graphics memory with their smaller copies.

These sizes were chosen by looks alone, about 5 feet away on a 2x screen, before any limit on the whole house. Doubling the triangles or tufts showed nothing more, and the coat is as fine as the master's. To make them lighter, cut in this order:

1. `--size 2048`, which frees about 67 MB of graphics memory per animal. On Mochi it does not show; on Chance single hairs on his cheeks and ears soften.
2. `TUFTS`, about 108 bytes and one triangle each. With half as many, Mochi's long coat starts to look like shingles.
3. `--skin 60000` for Chance, which shows in his nostrils.

## Credits

The anatomy comes from [Vet Atlas](https://github.com/Ketbome/vet-atlas), which assembled it from the works below. All were changed here: cut into joints, reshaped, reposed and simplified. The bones of Chance's front paws are licensed for non-commercial use only; they shape the rig and are not in the files the page loads.

- [Cat Model](https://sketchfab.com/3d-models/cat-model-f79fccece2d2403586ac7407c4fe582b) and [Canine Model](https://sketchfab.com/3d-models/canine-model-5e9bd77e509c4b58aebab6385feae68c) by Lova Dahn, CC BY 4.0
- [Feline Skeleton Dec](https://sketchfab.com/3d-models/feline-skeleton-dec-a5d0bb8f55dc4f49b103cd20d65e0b17) and [Feline Ecorche Dec](https://sketchfab.com/3d-models/feline-ecorche-dec-4c08824eb4914ff4b6e71b4dc2ba080e) by westerly, CC BY 4.0
- [3D Dog Bone Project](https://sketchfab.com/3d-models/3d-dog-bone-project-partial-dog-skeleton-65a6c5db1c4c477aba475af5d86d59a5), Massey University, CC BY-SA 4.0
- [Greyhound pelvic limb CT](https://figshare.com/articles/dataset/greyhound_pelvic_limb_CT_scan/7240520) and [hindlimb anatomy](https://doi.org/10.6084/m9.figshare.7240529.v2), John Hutchinson, Royal Veterinary College, CC BY 4.0
- [Front leg of a dog](https://zenodo.org/records/21487908), Scan the World, CC BY-NC-SA 4.0
- [Edna Lawrence Nature Lab](https://sketchfab.com/risdnaturelab), Rhode Island School of Design, CC BY 4.0
- Muscles sculpted for Vet Atlas by its contributors, CC BY-SA 4.0
