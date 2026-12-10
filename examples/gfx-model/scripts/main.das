options gen2

// libwgf's gfx-model in daslang: a glTF file on a lit layer, under a circling camera. A model
// of it is created at once, and the file's nodes appear under it once it has loaded (libwgf's
// toy car: a body, a see-through cabin, four wheels, emissive headlights, and a spot light at
// each). Its parts are found by name, as any actor is (wgf_actor_find): the wheels turn, and H
// switches the headlights' lights. O stops the camera, and C flies it instead (wgf_fly.h): free
// (the mouse looks, WASD or the arrows move, Space and Left Control rise and fall), then first
// person (on the ground, at eye height), then circling again. Escape lands a flying camera, and
// otherwise quits where quitting means anything.
//
// Edit and save while it runs: it reloads, its world and its camera retained.

require wgf
require wgf_runtime
require math

let MODEL_PATH = "models/toy_car.glb"

var layer : uint
var camera : uint
var car : uint
var orbit = true
var lights = true
var angle : float
var roll : float
var fly = WGF_FLY_MODE_NONE // NONE: circling

def wheel(i : int) : string {
    return (i == 0 ? "toy_car/body/wheel_fl" : i == 1 ? "toy_car/body/wheel_fr" : i == 2 ? "toy_car/body/wheel_rl"
            : "toy_car/body/wheel_rr")
}

// The camera circling, flown free, or walked in first person, in that order.
def next_camera() {
    fly = (fly == WGF_FLY_MODE_NONE ? WGF_FLY_MODE_FREE : fly == WGF_FLY_MODE_FREE ? WGF_FLY_MODE_FIRST_PERSON
           : WGF_FLY_MODE_NONE)
    if (fly == WGF_FLY_MODE_FIRST_PERSON) { // down to eye height, looking level
        let at = wgf_actor_get_position(camera)
        wgf_actor_set_position(camera, at.x, 1.2, at.z)
        wgf_fly_set_look(camera, wgf_fly_get_look(camera).x, 0.0)
    }
    wgf_fly_set_mode(camera, fly)
}

[export]
def configure() {
    wgf_window_set_title("libwgf model (daslang)")
    wgf_window_set_size(1000, 600)
    wgf_window_set_flags(WGF_WINDOW_FLAG_MSAA)
    wgf_window_set_resizable(true)
    wgf_app_enable_gltf() // the toy car is a glTF file: without it, wgf_mesh_create returns 0
    wgf_debug_set_fps_style(0u, 12.0, 10.0, 16.0, wgf_color_make(0, 255, 0, 255))
    wgf_debug_set_fps_visible(true)
}

[export]
def init() {
    if (is_reload()) { // libwgf retains the world: only the script's own state comes back
        layer = uint(runtime_load_int("layer", 0))
        camera = uint(runtime_load_int("camera", 0))
        car = uint(runtime_load_int("car", 0))
        orbit = runtime_load_int("orbit", 1) != 0
        lights = runtime_load_int("lights", 1) != 0
        angle = runtime_load_float("angle", 0.0)
        roll = runtime_load_float("roll", 0.0)
        fly = runtime_load_int("fly", WGF_FLY_MODE_NONE)
        return
    }
    wgf_asset_set_host("assets")
    wgf_render_set_clear_color(wgf_color_make(20, 22, 28, 255))

    camera = wgf_camera3d_create()
    layer = wgf_layer3d_create()
    wgf_layer3d_set_camera(layer, camera)
    wgf_layer3d_set_ambient(layer, WGF_COLOR_WHITE, 0.2)
    let sun = wgf_light_create(WGF_LIGHT_TYPE_DIRECTIONAL)
    wgf_actor_look_at(sun, -0.5, -1.0, -0.4, 0.0, 1.0, 0.0) // from the origin, shining that way
    wgf_light_set_intensity(sun, 2.0)
    wgf_actor_set_parent(sun, layer)

    let plane = wgf_mesh_create_plane(14.0, 14.0, 0)
    let floor = wgf_model_create(plane)
    wgf_resource_release(plane) // the model retains its own reference
    let ground = wgf_material_create(WGF_MATERIAL_SHADING_PBR)
    wgf_material_set_vec4(ground, "base_color", 0.12, 0.12, 0.13, 1.0)
    wgf_material_set_float(ground, "roughness", 0.9)
    wgf_model_set_material(floor, -1, ground)
    wgf_resource_release(ground)
    wgf_actor_set_parent(floor, layer)

    let mesh = wgf_mesh_create(MODEL_PATH) // loading: its model doesn't draw anything until it is READY
    car = wgf_model_create(mesh)
    wgf_resource_release(mesh)
    wgf_actor_set_parent(car, layer)
}

[export]
def before_reload() {
    runtime_store_int("layer", int(layer))
    runtime_store_int("camera", int(camera))
    runtime_store_int("car", int(car))
    runtime_store_int("orbit", orbit ? 1 : 0)
    runtime_store_int("lights", lights ? 1 : 0)
    runtime_store_float("angle", angle)
    runtime_store_float("roll", roll)
    runtime_store_int("fly", fly)
}

[export]
def frame() {
    let dt = wgf_loop_get_frame_delta_time()
    // loaded: its mesh READY, and with that its nodes created and its animations there
    let loaded = wgf_resource_get_status(wgf_model_get_mesh(car)) == WGF_RESOURCE_STATUS_READY
    if (wgf_keyboard_is_pressed(WGF_KEY_ESCAPE) && fly != WGF_FLY_MODE_NONE) {
        fly = WGF_FLY_MODE_NONE // landed: circling again
        wgf_fly_set_mode(camera, fly)
    } elif (wgf_app_can_quit() && wgf_keyboard_is_pressed(WGF_KEY_ESCAPE)) {
        wgf_app_quit()
    }
    if (wgf_keyboard_is_pressed(WGF_KEY_C)) {
        next_camera()
    }
    if (wgf_keyboard_is_pressed(WGF_KEY_O)) {
        orbit = !orbit
    }
    if (loaded && wgf_keyboard_is_pressed(WGF_KEY_H)) {
        lights = !lights
        wgf_actor_set_enabled(wgf_actor_find(car, "toy_car/body/headlight_l/headlight_l_beam"), lights)
        wgf_actor_set_enabled(wgf_actor_find(car, "toy_car/body/headlight_r/headlight_r_beam"), lights)
    }
    if (fly == WGF_FLY_MODE_NONE) { // flying, wgf_fly moves it before the frame
        if (orbit) {
            angle += dt * 0.25
        }
        wgf_actor_set_position(camera, 7.0 * sin(angle), 3.0, 7.0 * cos(angle))
        wgf_actor_look_at(camera, 0.0, 0.5, 0.0, 0.0, 1.0, 0.0)
    }
    roll += dt * 3.0 // the wheels, found by name
    if (loaded) {
        for (i in range(4)) {
            wgf_actor_set_rotation(wgf_actor_find(car, wheel(i)), roll, 0.0, 0.0)
        }
    }

    wgf_layer3d_draw(layer)
    wgf_draw_text(0u, loaded ? "libwgf glTF model: {MODEL_PATH}" : "libwgf glTF model: loading {MODEL_PATH}",
                  12.0, 36.0, 20.0, WGF_COLOR_RAYWHITE)
    let keys = (wgf_app_can_quit() ? "O: the camera   C: fly it   H: the headlights   ESC: quit"
                : "O: the camera   C: fly it   H: the headlights")
    wgf_draw_text(0u, keys, 12.0, 64.0, 16.0, WGF_COLOR_LIGHTGRAY)
    if (fly != WGF_FLY_MODE_NONE) {
        let how = (fly == WGF_FLY_MODE_FREE ? "free: mouse looks, WASD moves, Space / Ctrl up and down, ESC lands"
                   : "first person: mouse looks, WASD walks, ESC lands")
        wgf_draw_text(0u, how, 12.0, 86.0, 16.0, WGF_COLOR_GRAY)
    }
}

[export]
def main() {
    print("run this with the daslang host (../../README.md), not daslang\n")
}
