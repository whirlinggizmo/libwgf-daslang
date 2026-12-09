options gen2

// libwgf's ecs-scene-from-file in daslang: scenes from their files. A title
// (assets/scenes/title.scene: a 3D layer with its camera, a light, and a model turning, under a
// 2D layer of text) and a pause menu (assets/scenes/pause.scene: not opaque, so the title shows
// through it, paused), each created by one call and pushed, without any code that builds them.
// P pauses and resumes; without a key it does so by itself every second and a half. Escape
// quits where quitting means anything.
//
// Edit and save while it runs: it reloads, the stage and its scenes retained.

require wgf
require wgf_runtime

var title : uint
var pause_menu : uint
var since : float

[export]
def configure() {
    wgf_window_set_title("libwgf: ecs-scene-from-file (daslang)")
    wgf_window_set_size(640, 360)
}

[export]
def init() {
    if (is_reload()) { // libwgf retains the stage and its scenes: only their handles come back
        title = uint(runtime_load_int("title", 0))
        pause_menu = uint(runtime_load_int("pause_menu", 0))
        return
    }
    wgf_asset_set_host("assets")
    wgf_render_set_clear_color(wgf_color_make(20, 24, 36, 255))
    title = wgf_scene_create_from_file("scenes/title.scene")
    pause_menu = wgf_scene_create_from_file("scenes/pause.scene")
    wgf_stage_push_scene(title) // the change waits for its file
}

[export]
def before_reload() {
    runtime_store_int("title", int(title))
    runtime_store_int("pause_menu", int(pause_menu))
}

[export]
def frame() {
    if (wgf_app_can_quit() && wgf_keyboard_is_pressed(WGF_KEY_ESCAPE)) {
        wgf_app_quit()
    }
    since += wgf_loop_get_frame_delta_time()
    if ((wgf_keyboard_is_pressed(WGF_KEY_P) || since > 1.5) && !wgf_stage_is_changing()) {
        if (wgf_stage_get_top_scene() == title) {
            wgf_stage_push_scene(pause_menu)
        } elif (wgf_stage_get_top_scene() == pause_menu) {
            wgf_stage_pop_scene()
        }
        since = 0.0
    }
    wgf_stage_draw()
}

[export]
def main() {
    print("run this with the daslang host (../../README.md), not daslang\n")
}
