options gen2

// libwgf's ui-pinned in daslang: the UI pinned over a 3D world. A name tag and a health bar
// over each of five walkers, each the screen's UI placed each frame where its head shows
// (wgf_camera3d_world_to_screen, then wgf_ui_set_position), as a Unity game's screen-space
// canvas follows a world point. Each tag is a panel and a bar skinned from Kenney's UI Pack
// (CC0, assets/ui/kenney/): a nine-sliced panel, the bar's rail and its fill with round caps,
// so it is as sharp and as big at any distance. A head behind the camera hides its tag, and
// the nearer tags are drawn over the farther. A hit's damage number rises from a walker in
// immediate mode, drawn at its projected point (wgf_draw_text), the other way to draw 2D over 3D.
//
// Edit and save while it runs: it reloads, its world and its walkers' health retained.
//
//   Escape   quit, where quitting means anything

require wgf
require wgf_runtime
require math

let WALKERS = 5

var layer : uint
var camera : uint
var walkers : uint[5]
var health : float[5]
var t : float
var hit_walker = -1 // the last hit: its walker, the seconds since (past 1 it is gone), its damage
var hit_age = 2.0
var hit_amount = 0

def walker_name(i : int) : string {
    return i == 0 ? "Ash" : i == 1 ? "Bram" : i == 2 ? "Cleo" : i == 3 ? "Dov" : "Esme"
}

def walker_color(i : int) : uint {
    return (i == 0 ? wgf_color_make(230, 41, 55, 255) : i == 1 ? wgf_color_make(0, 121, 241, 255)
            : i == 2 ? wgf_color_make(253, 249, 0, 255) : i == 3 ? wgf_color_make(0, 228, 48, 255)
            : wgf_color_make(200, 122, 255, 255))
}

[export]
def configure() {
    wgf_window_set_title("libwgf UI pinned (daslang)")
    wgf_window_set_size(900, 700)
    wgf_window_set_flags(WGF_WINDOW_FLAG_MSAA)
}

[export]
def init() {
    if (is_reload()) { // libwgf retains the world and the style: only the script's own state comes back
        layer = uint(runtime_load_int("layer", 0))
        camera = uint(runtime_load_int("camera", 0))
        for (i in range(WALKERS)) {
            walkers[i] = uint(runtime_load_int("walker.{i}", 0))
            health[i] = runtime_load_float("health.{i}", 1.0)
        }
        t = runtime_load_float("t", 0.0)
        return
    }
    wgf_asset_set_host("assets")
    wgf_render_set_clear_color(wgf_color_make(24, 28, 36, 255))
    layer = wgf_layer3d_create()
    camera = wgf_camera3d_create()
    wgf_actor_set_parent(camera, layer)
    wgf_layer3d_set_camera(layer, camera)
    for (i in range(WALKERS)) {
        walkers[i] = wgf_shape3d_create()
        wgf_shape3d_set_cube(walkers[i], 0.8, 1.8, 0.8)
        wgf_shape3d_set_color(walkers[i], walker_color(i))
        wgf_actor_set_parent(walkers[i], layer)
        health[i] = 0.35 + 0.15 * float(i)
    }

    // the tags' look: a nine-sliced panel, and a bar of a rail and its fill, each with caps
    let panel = wgf_texture_create("ui/kenney/panel.png")
    let rail = wgf_texture_create("ui/kenney/rail.png")
    let rail_fill = wgf_texture_create("ui/kenney/rail_fill.png")
    wgf_ui_set_skin(WGF_UI_WIDGET_PANEL, WGF_UI_PART_BASE, WGF_UI_STATE_NORMAL, panel, 0.0, 0.0, 0.0, 0.0)
    wgf_ui_set_skin_borders(WGF_UI_WIDGET_PANEL, WGF_UI_PART_BASE, WGF_UI_STATE_NORMAL, 12.0, 12.0, 12.0, 12.0)
    wgf_ui_set_skin(WGF_UI_WIDGET_PROGRESS, WGF_UI_PART_BASE, WGF_UI_STATE_NORMAL, rail, 0.0, 0.0, 0.0, 0.0)
    wgf_ui_set_skin_borders(WGF_UI_WIDGET_PROGRESS, WGF_UI_PART_BASE, WGF_UI_STATE_NORMAL, 16.0, 0.0, 16.0, 0.0)
    wgf_ui_set_skin(WGF_UI_WIDGET_PROGRESS, WGF_UI_PART_FILL, WGF_UI_STATE_NORMAL, rail_fill, 0.0, 0.0, 0.0, 0.0)
    wgf_ui_set_skin_borders(WGF_UI_WIDGET_PROGRESS, WGF_UI_PART_FILL, WGF_UI_STATE_NORMAL, 16.0, 0.0, 16.0, 0.0)
    wgf_ui_set_fill(WGF_UI_WIDGET_PROGRESS, WGF_UI_FILL_CLIPPED, WGF_UI_FROM_LEFT)
    wgf_ui_set_style_value(WGF_UI_VALUE_BAR_WIDTH, 96.0)
    wgf_ui_set_style_value(WGF_UI_VALUE_BAR_HEIGHT, 16.0)
    wgf_ui_set_style_value(WGF_UI_VALUE_PADDING, 8.0)
    wgf_ui_set_style_value(WGF_UI_VALUE_GAP, 4.0)
    wgf_ui_set_style_color(WGF_UI_COLOR_TEXT, wgf_color_make(60, 64, 76, 255))
    wgf_resource_release(panel) // the style retains its own references
    wgf_resource_release(rail)
    wgf_resource_release(rail_fill)
}

[export]
def before_reload() {
    runtime_store_int("layer", int(layer))
    runtime_store_int("camera", int(camera))
    for (i in range(WALKERS)) {
        runtime_store_int("walker.{i}", int(walkers[i]))
        runtime_store_float("health.{i}", health[i])
    }
    runtime_store_float("t", t)
}

// Where walker `i`'s head shows: x and y on the screen, and its depth (below 0 behind the camera).
def head_of(i : int) : float3 {
    let at = wgf_actor_get_position(walkers[i])
    return wgf_camera3d_world_to_screen(camera, at.x, at.y + 1.2, at.z)
}

def walk(dt : float) {
    for (i in range(WALKERS)) {
        let radius = 2.0 + 1.2 * float(i)
        let speed = 0.5 - 0.07 * float(i)
        let angle = t * speed + 1.3 * float(i)
        wgf_actor_set_position(walkers[i], cos(angle) * radius, 0.9, sin(angle) * radius)
        health[i] = min(1.0, health[i] + dt * 0.03) // healing
    }
    hit_age += dt
    if (hit_age > 1.5) { // another hit, on the next walker
        hit_walker = (hit_walker + 1) % WALKERS
        hit_amount = 10 + int(fmod(t * 37.0, 30.0))
        hit_age = 0.0
        health[hit_walker] = max(0.0, health[hit_walker] - float(hit_amount) / 100.0)
    }
}

// The tags, farthest first, so the nearer are drawn over them.
def tags() {
    var order : int[5]
    var depth : float[5]
    for (i in range(WALKERS)) {
        order[i] = i
        depth[i] = head_of(i).z
    }
    for (i in range(1, WALKERS)) { // by depth, farthest first
        var j = i
        while (j > 0 && depth[order[j]] > depth[order[j - 1]]) {
            let swap = order[j]
            order[j] = order[j - 1]
            order[j - 1] = swap
            j--
        }
    }
    if (!wgf_ui_begin()) {
        return
    }
    for (i in range(WALKERS)) {
        let w = order[i]
        let head = head_of(w)
        if (head.z < 0.0 || head.z > 1.0) { // behind the camera, or past its far plane
            continue
        }
        wgf_ui_begin_panel("tag{w}")
        wgf_ui_set_position(head.x, head.y, WGF_UI_ALIGN_CENTER, WGF_UI_ALIGN_END) // its bottom middle there
        wgf_ui_set_align(WGF_UI_ALIGN_CENTER, WGF_UI_ALIGN_CENTER)
        wgf_ui_label(walker_name(w), 16.0)
        wgf_ui_progress(health[w])
        wgf_ui_end_panel()
    }
    wgf_ui_end()
}

// The last hit's damage, rising from the walker and fading: 2D in immediate mode, drawn at its
// projected point.
def damage() {
    if (hit_walker < 0 || hit_age > 1.0) {
        return
    }
    let at = wgf_actor_get_position(walkers[hit_walker])
    let shown = wgf_camera3d_world_to_screen(camera, at.x + 0.5, at.y + 0.4 + hit_age * 0.8, at.z)
    if (shown.z < 0.0 || shown.z > 1.0) {
        return
    }
    let fade = 1.0 - hit_age
    wgf_draw_text(0u, "-{hit_amount}", shown.x, shown.y, 24.0, wgf_color_make(255, 90, 60, int(255.0 * fade)))
}

[export]
def frame() {
    let dt = wgf_loop_get_frame_delta_time()
    t += dt
    if (wgf_app_can_quit() && wgf_keyboard_is_pressed(WGF_KEY_ESCAPE)) {
        wgf_app_quit()
    }
    walk(dt)
    wgf_actor_set_position(camera, cos(t * 0.15) * 14.0, 6.0, sin(t * 0.15) * 14.0)
    wgf_actor_look_at(camera, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0)

    wgf_draw_begin_3d(camera)
    wgf_draw_grid(24, 1.0, WGF_COLOR_DARKGRAY)
    wgf_draw_end_3d()
    wgf_layer3d_draw(layer)
    damage()
    tags()
    wgf_draw_text(0u, "libwgf UI pinned to the world", 12.0, 12.0, 24.0, WGF_COLOR_RAYWHITE)
    wgf_draw_text(0u, "each tag the screen's UI, placed where its walker's head shows", 12.0, 42.0, 16.0,
                  WGF_COLOR_LIGHTGRAY)
}

[export]
def main() {
    print("run this with the daslang host (../../README.md), not daslang\n")
}
