# The Blender add-on

From libwgf 0.1.0's `docs/BUILDING.md`, "The Blender add-on", as it is there: a file it names (a tool, another doc) is libwgf's repository's.

`libwgf_export` exports a `.blend` file as a `.glb` that a libwgf game loads, with an action's markers as its clip's events, and, where it is asked for, a scene file with what is hidden, what collides, and what behaves. It requires Blender 4.2 or newer. It is installed from `tools/libwgf_export.zip` of an unpacked libwgf: in Blender, Preferences, Get Extensions, Install from Disk; or from a command:

```sh
blender --command extension install-file -r user_default -e libwgf_export.zip
```

**The panel** is the "libwgf" tab of the 3D view's sidebar (the N key). Its settings are saved in the `.blend`:

| Setting | What it chooses |
| --- | --- |
| File | the `.glb` to write; empty, the `.blend`'s own name beside it |
| Export | the whole scene, the selected objects, or a collection |
| Clips | the actions in use (where there is one armature alone, each action that moves its bones); every action; the NLA tracks; the whole timeline as one clip; or none |
| Events | whose markers are events: Auto is an action's in its clip, and the scene's where the timeline is one clip |
| Textures | the images inside the `.glb`, or outside, in a folder: empty, `textures` beside the `.glb` |
| Deform bones only | leaves out the bones that don't move a mesh |
| Write a scene file | a `.scene` beside the `.glb` ("The scene file", below) |
| Assets | the game's assets folder, which the scene file names the `.glb` from; empty, the folder named `assets` that the `.glb` is in |

Check finds problems without writing anything, and Export writes the file after the same checks. Go to selects the object, or shows the action at the frame.

**From a script**, the same export with the same settings. An option replaces a setting for that run alone:

```sh
blender -b crypt.blend --command wgf_export [--out crypt.glb] [--strict] [--check]
        [--clips actions|every|nla|timeline|none] [--events auto|action|scene|none] [--collection NAME]
        [--textures inside|outside] [--folder PATH] [--scene] [--assets PATH]
```

`--strict` doesn't write a file where a problem is found, and exits with 1; it exits with 1 too where one is found only as the file is written: a clip whose markers were lost, or animation that no clip was made of. A model without any animation isn't a problem, whatever `--clips` is: that no clips were found is stated. `--check` finds problems alone.

**Events.** A marker is placed on an action in the Action Editor (Marker, Show Pose Markers), and its name is the event's: a marker `hit` at frame 13 of an action that starts at frame 0, at 30 frames a second, is `hit` at 0.433 s. Each clip starts at 0, whatever its first frame is. In the file they are the clip's custom properties, `event.hit`, which wgf_mesh.h describes at `wgf_mesh_add_animation_event`, and a game pops them by `wgf_model_pop_animation_event`.

**Textures outside.** The `.glb` names its images by paths relative to it, and libwgf loads one texture for the models that name one file, so a character's pieces exported to one folder share theirs. An image is written under its name in Blender: one file for images that are the same, and a number after the second of two that differ, which is reported. The summary states how many files there already were changed, since another model's image of the same name would be too. The folder must be under the game's assets, as the `.glb` is.

**The scene file** (`crypt.scene`, "Scene files") is a prefab named for the `.glb`, and an actor of it: `wgf_scene_file_spawn` places the level, and `wgf_scene_file_find_prefab` finds it as a piece of another. Its blocks name the `.glb`'s nodes, one for each object with something to state:

| In Blender | In the scene file |
| --- | --- |
| hidden in renders (the camera icon) | `visible=false`: loaded, and not drawn |
| a rigid body: passive, active, animated | a `body3d`: static, dynamic, kinematic, with its friction and bounciness, and an active one's mass and damping |
| its shape: box, sphere, capsule, convex hull, mesh | the same, measured from the object's mesh with its scale; a cylinder, a cone, or a compound is its hull, and so is the mesh of a body that moves |
| its collision collections, the first 15 | `collision_layer` and `collision_mask`, where a body isn't in the first alone |
| an object named `Wall-col` | the collision shape of `Wall`, not drawn, with the friction and collections of `Wall`'s rigid body; without a `Wall`, a static body. The parent decides where two have the name |
| a custom property `behavior` | a behavior of that name; `behavior.speed` is its parameter `speed`: a number, text, true or false, or a list of numbers |

An object's own settings are in the "libwgf" panel of its Object Properties: hidden, collision (none, static, dynamic, kinematic, or a sensor), its shape, and its behavior. **Of what an object states of its collision, the most deliberate is used**: that setting, then its rigid body, then its name. Check lists where the first two differ. An empty drawn as a cube or a sphere is a sensor of that size. The objects of a collection placed several times have their lines in each place.

An export replaces a scene file that an export wrote, and refuses one that it didn't. What is added by hand belongs in a file of its own. A body requires `wgf_app_enable_physics3d`, and the `.glb` `wgf_app_enable_gltf`.

**A `-col` object of a body that moves** is its child, so that it moves with it, and is its hull (`model=` of its `body3d` line); one that isn't its child is reported.

**An object that places a collection of another `.blend`** (File, Link) places that file's own export: its scene file's prefab, at the object, with its bodies, behaviors, and what it places in turn. It isn't copied into this `.glb`. The other file is found by its own export's settings, and is exported once itself, with Write a scene file; until then Check reports it, and a game shows the placeholder. One whose `.glb` isn't in the assets folder is copied into this one, reported, as it is where a scene file isn't asked for; and so is one made local or overridden (Library Override).

It doesn't hide a light (reported).

**What Check finds:** a marker outside its clip, without a name, there twice, or with letters outside ASCII, which a game reads as codes; an action or a scene's markers left out; an NLA strip that has lost its action; an image that is missing, is at a path of this computer's, or is named with other capitals than its file; a vertex moved by more than four bones; shape keys, which libwgf doesn't read; an object hidden in renders, which is written; for a scene file, a name it can't state (over 63 letters, or with a quote, a slash, or a letter outside ASCII), a property that isn't a behavior's parameter, and a shape that isn't the one asked for; and a frame rate with a base other than 1.
