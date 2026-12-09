options gen2

// libwgf's ecs-scenes in daslang: scenes and scene flow. A title, play (a shape turning by its
// motion), a pause menu laid over play (not opaque: play shows through it, paused, frozen), and
// game over, changed through each transition in turn: fade, slides, wipe, iris. Space goes on
// to the next scene, P pauses and resumes; without a key it goes on by itself every second and
// a half. Escape quits where quitting means anything.
//
// Edit and save while it runs: it reloads, the stage and its scenes retained.

require wgf
require wgf_runtime

let W = 640.0
let H = 360.0

var title : uint
var play : uint
var paused_menu : uint
var over : uint
var since : float
var next_transition : int
var pauses : int

// A scene with one 2D layer: a backdrop in `color` (a band instead, when see-through) and a line of text.
def scene(text : string; color : uint; backdrop : bool) : uint {
    let s = wgf_scene_create()
    let layer = wgf_layer2d_create()
    let line = wgf_text_create(0u)
    wgf_scene_add_layer(s, layer)
    let back = wgf_shape2d_create()
    if (backdrop) {
        wgf_shape2d_set_rectangle(back, W, H)
        wgf_shape2d_set_color(back, color)
    } else {
        wgf_shape2d_set_rectangle(back, W, 80.0)
        wgf_shape2d_set_color(back, wgf_color_make(0, 0, 0, 160))
        wgf_actor_set_position(back, 0.0, H / 2.0 - 40.0, 0.0)
    }
    wgf_shape2d_set_pivot(back, 0.0, 0.0) // from the screen's top-left
    wgf_actor_set_parent(back, layer)
    wgf_text_set_string(line, text)
    wgf_text_set_font_size(line, 28.0)
    wgf_text_set_color(line, WGF_COLOR_WHITE)
    wgf_actor_set_position(line, 40.0, H / 2.0 - 14.0, 0.0)
    wgf_actor_set_parent(line, layer)
    return s
}

[export]
def configure() {
    wgf_window_set_title("libwgf: ecs-scenes (daslang)")
    wgf_window_set_size(int(W), int(H))
}

[export]
def init() {
    if (is_reload()) { // libwgf retains the stage and its scenes: only the script's own state comes back
        title = uint(runtime_load_int("title", 0))
        play = uint(runtime_load_int("play", 0))
        paused_menu = uint(runtime_load_int("paused_menu", 0))
        over = uint(runtime_load_int("over", 0))
        next_transition = runtime_load_int("next_transition", 0)
        pauses = runtime_load_int("pauses", 0)
        return
    }
    wgf_render_set_clear_color(wgf_color_make(0, 0, 0, 255))
    title = scene("libwgf: ecs-scenes -- the title", wgf_color_make(40, 60, 120, 255), true)
    play = scene("play", wgf_color_make(30, 90, 50, 255), true)
    paused_menu = scene("paused (play frozen under it)", 0u, false)
    over = scene("game over", wgf_color_make(120, 30, 30, 255), true)
    wgf_scene_set_opaque(paused_menu, false)

    let spinner = wgf_shape2d_create() // on play's layer: it turns while play runs
    wgf_shape2d_set_rectangle(spinner, 80.0, 80.0)
    wgf_shape2d_set_color(spinner, WGF_COLOR_GOLD)
    wgf_actor_set_position(spinner, W - 120.0, H / 2.0, 0.0)
    wgf_actor_set_parent(spinner, wgf_scene_get_layer(play, 0))
    wgf_actor_add_component(spinner, WGF_COMPONENT_MOTION)
    wgf_motion_set_spin(spinner, 0.0, 0.0, 2.0)

    wgf_stage_set_transition_color(wgf_color_make(10, 10, 16, 255))
    wgf_stage_push_scene(title)
}

[export]
def before_reload() {
    runtime_store_int("title", int(title))
    runtime_store_int("play", int(play))
    runtime_store_int("paused_menu", int(paused_menu))
    runtime_store_int("over", int(over))
    runtime_store_int("next_transition", next_transition)
    runtime_store_int("pauses", pauses)
}

// The next transition of the kinds, in turn.
def next_kind() {
    let kind = (next_transition == 0 ? WGF_TRANSITION_FADE : next_transition == 1 ? WGF_TRANSITION_SLIDE_LEFT
                : next_transition == 2 ? WGF_TRANSITION_IRIS : next_transition == 3 ? WGF_TRANSITION_SLIDE_DOWN
                : next_transition == 4 ? WGF_TRANSITION_WIPE : next_transition == 5 ? WGF_TRANSITION_SLIDE_UP
                : WGF_TRANSITION_SLIDE_RIGHT)
    wgf_stage_set_transition(kind, 0.8)
    next_transition = (next_transition + 1) % 7
}

// On from the top: title to play, play to its pause menu, the menu back to play (the second
// time to game over), game over to the title.
def go_on() {
    let top = wgf_stage_get_top_scene()
    if (wgf_stage_is_changing()) {
        return
    }
    next_kind()
    if (top == title) {
        wgf_stage_replace_scene(play)
    } elif (top == play) {
        wgf_stage_set_transition(WGF_TRANSITION_NONE, 0.0) // a pause menu opens at once
        wgf_stage_push_scene(paused_menu)
    } elif (top == paused_menu) {
        wgf_stage_set_transition(WGF_TRANSITION_NONE, 0.0)
        wgf_stage_pop_scene()
        pauses++
        if (pauses % 2 == 0) {
            next_kind()
            wgf_stage_replace_scene(over)
        }
    } else {
        wgf_stage_replace_scene(title)
    }
    since = 0.0
}

[export]
def frame() {
    if (wgf_app_can_quit() && wgf_keyboard_is_pressed(WGF_KEY_ESCAPE)) {
        wgf_app_quit()
    }
    since += wgf_loop_get_frame_delta_time()
    if (wgf_keyboard_is_pressed(WGF_KEY_SPACE) || since > 1.5) {
        go_on()
    }
    if (wgf_keyboard_is_pressed(WGF_KEY_P) && !wgf_stage_is_changing()) {
        if (wgf_stage_get_top_scene() == play) {
            wgf_stage_push_scene(paused_menu)
        } elif (wgf_stage_get_top_scene() == paused_menu) {
            wgf_stage_pop_scene()
        }
    }
    wgf_stage_draw()
}

[export]
def main() {
    print("run this with the daslang host (../../README.md), not daslang\n")
}
