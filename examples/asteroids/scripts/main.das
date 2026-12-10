options gen2

// Asteroids on libwgf, in daslang: a port of libwgf's games/asteroids (Haxe), on the C API,
// as libwgf-zenc's examples/asteroids is in Zen C. Edit and save while it plays: it reloads.
//
// The world is the game's scene file (assets/scenes/asteroids.scene). The ecs moves
// everything, wraps it, ages bullets and explosions out, and finds the overlaps; this code
// only sets intent and keeps the score. Where the Haxe game has behavior classes its
// binding's runtime drives, this collects the world's events itself each tick (take_events)
// and calls the ship's and the rocks' functions.
//
// A reload keeps the world (libwgf holds it) and the game's state (before_reload stores it,
// init loads it).

require wgf
require wgf_runtime
require math

require sounds

let WIDTH = 960
let HEIGHT = 720

let STATE_TITLE = 0
let STATE_PLAYING = 1
let STATE_GAME_OVER = 2

let ROCK_LARGE = 0
let ROCK_MEDIUM = 1
let ROCK_SMALL = 2

let SHIP_LAYER = 1 // the collision layers (the scene file sets them): the ship 1, rocks 2, bullets 4
let BULLET_LAYER = 4

// the ship
let TURN = 4.2 // radians a second
let THRUST = 420.0 // units a second, a second
let BULLET_SPEED = 560.0
let FIRE_EVERY = 0.16
let BULLETS_MAX = 6
let SAFE_FOR = 2.0

// ---- the state ---------------------------------------------------------------------------

var world : uint
var scene_file : uint
var rock_prefabs : uint[3]
var bullet_prefab : uint
var explosion_prefab : uint
var ship_prefab : uint
var state : int
var score : int
var lives : int
var wave : int
var best : int
var ready : bool
var wave_delay : float
var respawn_delay : float

// the one ship's behavior data (Ship.hx's fields)
var ship : uint
var flame : uint
var cooldown : float
var safe : float
var thrusting : bool

// ---- rocks -------------------------------------------------------------------------------

def rock_radius(size : int) : float {
    return size == ROCK_LARGE ? 44.0 : size == ROCK_MEDIUM ? 24.0 : 12.0
}

def rock_speed(size : int) : float {
    return size == ROCK_LARGE ? 50.0 : size == ROCK_MEDIUM ? 90.0 : 140.0
}

def rock_points(size : int) : int {
    return size == ROCK_LARGE ? 20 : size == ROCK_MEDIUM ? 50 : 100
}

def rock_spawn_toward(size : int; x, y, angle : float) : uint {
    let rock = wgf_prefab_spawn_at(rock_prefabs[size], world, x, y, 0.0, 0.0)
    let speed = rock_speed(size) * wgf_rng_next_range(wgf_rng_get_global(), 0.7, 1.3)
    wgf_motion_set_velocity(rock, cos(angle) * speed, sin(angle) * speed, 0.0)
    wgf_motion_set_spin(rock, 0.0, 0.0, wgf_rng_next_range(wgf_rng_get_global(), -1.5, 1.5))
    wgf_behavior_set_param(rock, wgf_actor_find_behavior(rock, "Rock"), "size", "{size}")
    return rock
}

def rock_spawn(size : int; x, y : float) : uint {
    return rock_spawn_toward(size, x, y, wgf_rng_next_range(wgf_rng_get_global(), 0.0, PI * 2.0))
}

def rock_size(rock : uint) : int {
    return int(wgf_behavior_get_param_number(rock, wgf_actor_find_behavior(rock, "Rock"), "size"))
}

// The world's CREATED event for a Rock behavior: its outline, jagged at random.
def rock_on_create(rock : uint) {
    let radius = rock_radius(rock_size(rock))
    let corners = 9 + wgf_rng_next_int(wgf_rng_get_global(), 0, 3)
    var points : float[24]
    for (i in range(corners)) {
        let a = float(i) / float(corners) * PI * 2.0
        let r = radius * wgf_rng_next_range(wgf_rng_get_global(), 0.72, 1.08)
        points[i * 2] = cos(a) * r
        points[i * 2 + 1] = sin(a) * r
    }
    wgf_shape2d_set_polygon(rock, unsafe(addr(points[0])), corners * 2) // a rock is a shape
}

// Sparks at (x, y), as many as the size calls for: an emitter's burst, ending itself with
// its last spark.
def rock_explosion(x, y : float; size : int) {
    let sparks = wgf_prefab_spawn_at(explosion_prefab, world, x, y, 0.0, 0.0)
    wgf_emitter2d_burst(sparks, size == ROCK_LARGE ? 40 : size == ROCK_MEDIUM ? 24 : 14)
}

def bang(size : int) {
    if (size == ROCK_LARGE) {
        sounds_play(bang_large)
    } elif (size == ROCK_MEDIUM) {
        sounds_play(bang_medium)
    } else {
        sounds_play(bang_small)
    }
}

def rock_split(rock : uint) {
    let at = wgf_actor_get_position(rock)
    let size = rock_size(rock)
    add_score(rock_points(size))
    rock_explosion(at.x, at.y, size)
    bang(size)
    wgf_actor_destroy(rock, WGF_ACTOR_DESTROY_CHILDREN)
    if (size != ROCK_SMALL) {
        let heading = wgf_rng_next_range(wgf_rng_get_global(), 0.0, PI * 2.0)
        rock_spawn_toward(size + 1, at.x, at.y, heading)
        rock_spawn_toward(size + 1, at.x, at.y, heading + PI * wgf_rng_next_range(wgf_rng_get_global(), 0.6, 1.4))
    }
}

// The world's TRIGGER_ENTER event for a rock: what it met, and that one's layer.
def rock_on_trigger_enter(rock, other : uint; layer : int) {
    if (layer == BULLET_LAYER) {
        wgf_actor_destroy(other, WGF_ACTOR_DESTROY_CHILDREN)
        rock_split(rock)
    } elif (layer == SHIP_LAYER) {
        ship_explode()
        rock_split(rock)
    }
}

// ---- the ship ----------------------------------------------------------------------------
// It turns the input into intent -- a spin to turn, thrust added to its velocity, a bullet
// fired -- and the ecs does the rest (its motion's damping and top speed, wrapping at the
// screen's edge). A new ship can't be hit for its first two seconds (its collider switched
// off), and blinks meanwhile.

// The world's CREATED event for the Ship behavior.
def ship_on_create(actor : uint) {
    ship = actor
    cooldown = 0.0
    safe = SAFE_FOR
    thrusting = false
    wgf_actor_set_collidable(actor, false) // safe while it blinks
    flame = wgf_actor_find(actor, "emitter2d") // its part, found once
}

def ship_on_destroy() {
    ship = 0u
    sounds_thrust(false)
}

def ship_tick(dt : float) {
    if (ship == 0u || state != STATE_PLAYING) {
        return
    }
    if (safe > 0.0) {
        safe -= dt
        let blink_on = int(safe * 8.0) % 2 == 0
        wgf_actor_set_visible(ship, safe <= 0.0 || blink_on)
        if (safe <= 0.0) {
            wgf_actor_set_collidable(ship, true) // rocks again
        }
    }

    let stick = wgf_gamepad_get_stick(0, WGF_GAMEPAD_STICK_LEFT)
    var turn = 0.0
    if (wgf_keyboard_is_down(WGF_KEY_LEFT) || wgf_keyboard_is_down(WGF_KEY_A)
            || wgf_gamepad_is_down(0, WGF_GAMEPAD_BUTTON_DPAD_LEFT) || stick.x < -0.4) {
        turn -= 1.0
    }
    if (wgf_keyboard_is_down(WGF_KEY_RIGHT) || wgf_keyboard_is_down(WGF_KEY_D)
            || wgf_gamepad_is_down(0, WGF_GAMEPAD_BUTTON_DPAD_RIGHT) || stick.x > 0.4) {
        turn += 1.0
    }
    wgf_motion_set_spin(ship, 0.0, 0.0, turn * TURN)

    let rotation = wgf_actor_get_rotation(ship)
    let dx = cos(rotation.z)
    let dy = sin(rotation.z)
    let thrust = (wgf_keyboard_is_down(WGF_KEY_UP) || wgf_keyboard_is_down(WGF_KEY_W)
            || wgf_gamepad_is_down(0, WGF_GAMEPAD_BUTTON_SOUTH)
            || wgf_gamepad_get_trigger(0, WGF_GAMEPAD_TRIGGER_RIGHT) > 0.3)
    let v = wgf_motion_get_velocity(ship)
    if (thrust) {
        wgf_motion_set_velocity(ship, v.x + dx * THRUST * dt, v.y + dy * THRUST * dt, 0.0)
    }
    if (thrust != thrusting) {
        thrusting = thrust
        sounds_thrust(thrust)
        wgf_emitter2d_set_emitting(flame, thrust)
    }

    cooldown -= dt
    let fire_down = (wgf_keyboard_is_down(WGF_KEY_SPACE) || wgf_gamepad_is_down(0, WGF_GAMEPAD_BUTTON_EAST)
            || wgf_gamepad_is_down(0, WGF_GAMEPAD_BUTTON_RIGHT_BUMPER))
    if (fire_down && cooldown <= 0.0 && wgf_actor_count_with_behavior("Bullet") < BULLETS_MAX) {
        cooldown = FIRE_EVERY
        let at = wgf_actor_get_position(ship)
        let bullet = wgf_prefab_spawn_at(bullet_prefab, world, at.x + dx * 18.0, at.y + dy * 18.0, 0.0, 0.0)
        wgf_motion_set_velocity(bullet, v.x + dx * BULLET_SPEED, v.y + dy * BULLET_SPEED, 0.0)
        sounds_play(fire)
    }
}

// Hit by a rock: an explosion where it was, and a life lost.
def ship_explode() {
    if (ship == 0u) {
        return
    }
    let at = wgf_actor_get_position(ship)
    rock_explosion(at.x, at.y, ROCK_SMALL)
    sounds_play(bang_large)
    wgf_actor_destroy(ship, WGF_ACTOR_DESTROY_CHILDREN)
    ship_on_destroy()
    ship_lost()
}

// The ship's outline at (x, y), pointing up: the HUD's lives.
def ship_draw_icon(x, y : float) {
    var points = fixed_array<float>(x, y - 12.0, x + 8.0, y + 10.0, x, y + 5.0, x - 8.0, y + 10.0)
    wgf_draw_polyline(unsafe(addr(points[0])), 8, true, 2.0, WGF_COLOR_SKYBLUE)
}

// ---- the game's states -------------------------------------------------------------------

def spawn_ship() {
    wgf_prefab_spawn_at(ship_prefab, world, float(WIDTH) / 2.0, float(HEIGHT) / 2.0, 0.0, 0.0)
}

def next_wave() {
    wave++
    for (_ in range(3 + wave)) {
        // at an edge, away from the ship in the middle, the random numbers drawn in the
        // Haxe game's order, so a seeded run matches it
        let side = wgf_rng_next_int(wgf_rng_get_global(), 0, 3)
        var x = 0.0
        var y = 0.0
        if (side == 1) {
            x = float(WIDTH)
        }
        if (side > 1) {
            x = wgf_rng_next_range(wgf_rng_get_global(), 0.0, float(WIDTH))
        }
        if (side == 3) {
            y = float(HEIGHT)
        }
        if (side < 2) {
            y = wgf_rng_next_range(wgf_rng_get_global(), 0.0, float(HEIGHT))
        }
        rock_spawn(ROCK_LARGE, x, y)
    }
}

// A new game: the rocks of the title cleared, the ship made, the first wave.
def start_game() {
    wgf_world_clear()
    ship_on_destroy()
    score = 0
    lives = 3
    wave = 0
    wave_delay = 0.0 // a delay left from the last game would cut this one's first wait short
    respawn_delay = 0.0
    state = STATE_PLAYING
    spawn_ship()
    next_wave()
    sounds_play(start)
}

// The ship was hit: a life lost, and the next ship in a while, or the game over.
def ship_lost() {
    lives--
    if (lives > 0) {
        respawn_delay = 2.0
    } else {
        state = STATE_GAME_OVER
        best = max(best, score)
        wgf_ui_set_focus("again")
        sounds_play(game_over)
    }
}

// The title's drifting rocks, behind its menu.
def title_field() {
    wgf_world_clear()
    ship_on_destroy()
    for (_ in range(6)) {
        let x = wgf_rng_next_range(wgf_rng_get_global(), 0.0, float(WIDTH))
        let y = wgf_rng_next_range(wgf_rng_get_global(), 0.0, float(HEIGHT))
        rock_spawn(ROCK_LARGE, x, y)
    }
}

def add_score(points : int) {
    let before = score / 10000
    score += points
    if (score / 10000 > before) { // a ship every 10,000 points
        lives++
        sounds_play(extra_life)
    }
}

// ---- the world's events ------------------------------------------------------------------

// What the Haxe binding's runtime does for its behavior classes: each event to the function
// of the behavior it is for. An event is four ints: what happened, the actor, and two more.
def take_events() {
    var events : int[256]
    var taken = wgf_world_pop_events(unsafe(addr(events[0])), 256)
    while (taken > 0) {
        for (e in range(taken / 4)) {
            let kind = events[e * 4]
            let actor = uint(events[e * 4 + 1])
            let second = events[e * 4 + 2]
            let third = events[e * 4 + 3]
            if (kind == WGF_WORLD_EVENT_CREATED) {
                if (wgf_handle_is_alive(actor)) {
                    let name = wgf_actor_get_behavior_name(actor, second)
                    if (name == "Ship") {
                        ship_on_create(actor)
                    } elif (name == "Rock") {
                        rock_on_create(actor)
                    }
                }
            } elif (kind == WGF_WORLD_EVENT_DESTROYED) {
                if (actor == ship) {
                    ship_on_destroy()
                }
            } elif (kind == WGF_WORLD_EVENT_TRIGGER_ENTER) {
                // one destroyed earlier in this batch is dropped, as the Haxe binding does
                let other = uint(second)
                if (wgf_handle_is_alive(actor) && wgf_handle_is_alive(other)
                        && wgf_actor_find_behavior(actor, "Rock") != 0) {
                    rock_on_trigger_enter(actor, other, third)
                }
            }
        }
        taken = wgf_world_pop_events(unsafe(addr(events[0])), 256)
    }
}

// ---- the screens -------------------------------------------------------------------------

// what an autopilot reads, and waits for (ready: the scene file loaded)
def publish() {
    wgf_probe_set_value("asteroids.state", double(state))
    wgf_probe_set_value("asteroids.score", double(score))
    wgf_probe_set_value("asteroids.lives", double(lives))
    wgf_probe_set_value("asteroids.wave", double(wave))
    wgf_probe_set_value("asteroids.ready", ready ? 1.0lf : 0.0lf)
}

def hud() {
    wgf_draw_text(0u, "{score}", 24.0, 16.0, 32.0, WGF_COLOR_WHITE)
    for (i in range(lives)) {
        ship_draw_icon(32.0 + float(i) * 26.0, 72.0)
    }
    wgf_draw_text_aligned(0u, "wave {wave}", float(WIDTH) - 24.0, 20.0, 18.0, WGF_COLOR_LIGHTGRAY,
                          WGF_TEXT_HALIGN_RIGHT, WGF_TEXT_VALIGN_TOP)
}

def title_screen() {
    if (!wgf_ui_begin()) {
        return
    }
    wgf_ui_begin_panel("title")
    wgf_ui_set_align(WGF_UI_ALIGN_CENTER, WGF_UI_ALIGN_START)
    wgf_ui_label("ASTEROIDS", 64.0)
    wgf_ui_label("turn: left and right   thrust: up   fire: space", 16.0)
    wgf_ui_spacer(16.0)
    if (wgf_ui_button("play", "Play") && ready) {
        start_game()
    }
    if (wgf_app_can_quit() && wgf_ui_button("quit", "Quit")) {
        wgf_app_quit()
    }
    if (best > 0) {
        wgf_ui_label("best: {best}", 18.0)
    }
    wgf_ui_end_panel()
    wgf_ui_end()
}

def game_over_screen() {
    if (!wgf_ui_begin()) {
        return
    }
    wgf_ui_begin_panel("over")
    wgf_ui_set_align(WGF_UI_ALIGN_CENTER, WGF_UI_ALIGN_START)
    wgf_ui_label("GAME OVER", 56.0)
    wgf_ui_label("score: {score}   best: {best}", 20.0)
    wgf_ui_spacer(12.0)
    if (wgf_ui_button("again", "Play again")) {
        start_game()
    }
    if (wgf_ui_button("title", "Title")) {
        state = STATE_TITLE
        title_field()
        wgf_ui_set_focus("play")
    }
    wgf_ui_end_panel()
    wgf_ui_end()
}

// ---- across a reload ---------------------------------------------------------------------

def store_state() {
    runtime_store_int("world", int(world))
    runtime_store_int("scene_file", int(scene_file))
    for (i in range(3)) {
        runtime_store_int("rock_prefab.{i}", int(rock_prefabs[i]))
    }
    runtime_store_int("bullet_prefab", int(bullet_prefab))
    runtime_store_int("explosion_prefab", int(explosion_prefab))
    runtime_store_int("ship_prefab", int(ship_prefab))
    runtime_store_int("state", state)
    runtime_store_int("score", score)
    runtime_store_int("lives", lives)
    runtime_store_int("wave", wave)
    runtime_store_int("best", best)
    runtime_store_int("ready", ready ? 1 : 0)
    runtime_store_float("wave_delay", wave_delay)
    runtime_store_float("respawn_delay", respawn_delay)
    runtime_store_int("ship", int(ship))
    runtime_store_int("flame", int(flame))
    runtime_store_float("cooldown", cooldown)
    runtime_store_float("safe", safe)
    runtime_store_int("thrusting", thrusting ? 1 : 0)
    sounds_store()
}

def load_state() {
    world = uint(runtime_load_int("world", 0))
    scene_file = uint(runtime_load_int("scene_file", 0))
    for (i in range(3)) {
        rock_prefabs[i] = uint(runtime_load_int("rock_prefab.{i}", 0))
    }
    bullet_prefab = uint(runtime_load_int("bullet_prefab", 0))
    explosion_prefab = uint(runtime_load_int("explosion_prefab", 0))
    ship_prefab = uint(runtime_load_int("ship_prefab", 0))
    state = runtime_load_int("state", STATE_TITLE)
    score = runtime_load_int("score", 0)
    lives = runtime_load_int("lives", 3)
    wave = runtime_load_int("wave", 0)
    best = runtime_load_int("best", 0)
    ready = runtime_load_int("ready", 0) != 0
    wave_delay = runtime_load_float("wave_delay", 0.0)
    respawn_delay = runtime_load_float("respawn_delay", 0.0)
    ship = uint(runtime_load_int("ship", 0))
    flame = uint(runtime_load_int("flame", 0))
    cooldown = runtime_load_float("cooldown", 0.0)
    safe = runtime_load_float("safe", 0.0)
    thrusting = runtime_load_int("thrusting", 0) != 0
    sounds_load()
}

// ---- what the host calls -----------------------------------------------------------------

[export]
def configure() {
    wgf_window_set_title("Asteroids (daslang)")
    wgf_window_set_size(WIDTH, HEIGHT)
    // the design the game is written in, fitted to any window or screen, bars around it
    wgf_presentation_set(WGF_PRESENTATION_MODE_FIT, WIDTH, HEIGHT)
    wgf_presentation_set_bar_color(wgf_color_make(2, 3, 6, 255))
    wgf_app_enable_autopilot() // LIBWGF_AUTOPILOT can fly it (autopilot/)
    wgf_app_enable_emitters() // the ship's flame and the explosions (the scene file's emitter2d lines)
}

[export]
def init() {
    if (is_reload()) {
        load_state()
        return
    }
    wgf_asset_set_host("assets")
    wgf_render_set_clear_color(wgf_color_make(6, 8, 14, 255))
    world = wgf_layer2d_create()
    scene_file = wgf_scene_file_create("scenes/asteroids.scene")
    lives = 3
    sounds_init()
    wgf_ui_set_style_color(WGF_UI_COLOR_PANEL, wgf_color_make(14, 18, 30, 230))
    wgf_ui_set_style_color(WGF_UI_COLOR_BUTTON, wgf_color_make(32, 40, 62, 255))
    wgf_ui_set_style_color(WGF_UI_COLOR_BUTTON_HOVERED, wgf_color_make(48, 60, 92, 255))
    wgf_ui_set_style_color(WGF_UI_COLOR_FOCUS, wgf_color_make(120, 220, 255, 255))
    wgf_ui_set_style_value(WGF_UI_VALUE_CORNER_RADIUS, 6.0)
    publish()
}

[export]
def before_reload() {
    store_state()
}

[export]
def tick() {
    let dt = wgf_loop_get_tick_delta_time()
    take_events()
    ship_tick(dt)
    if (state == STATE_PLAYING) {
        if (ship == 0u && respawn_delay > 0.0) {
            respawn_delay -= dt
            if (respawn_delay <= 0.0) {
                spawn_ship()
            }
        }
        if (wgf_actor_count_with_behavior("Rock") == 0) {
            wave_delay += dt
            if (wave_delay > 1.5) {
                wave_delay = 0.0
                next_wave()
            }
        }
    }
    publish()
}

[export]
def frame() {
    if (!ready && wgf_resource_get_status(scene_file) == WGF_RESOURCE_STATUS_READY) {
        ready = true
        rock_prefabs[0] = wgf_scene_file_find_prefab(scene_file, "rock_large")
        rock_prefabs[1] = wgf_scene_file_find_prefab(scene_file, "rock_medium")
        rock_prefabs[2] = wgf_scene_file_find_prefab(scene_file, "rock_small")
        bullet_prefab = wgf_scene_file_find_prefab(scene_file, "bullet")
        explosion_prefab = wgf_scene_file_find_prefab(scene_file, "explosion")
        ship_prefab = wgf_scene_file_find_prefab(scene_file, "ship")
        title_field()
        wgf_ui_set_focus("play")
    }
    wgf_layer2d_draw(world)
    if (state == STATE_TITLE) {
        title_screen()
    } elif (state == STATE_PLAYING) {
        hud()
    } else {
        hud()
        game_over_screen()
    }
    if (wgf_app_can_quit() && wgf_keyboard_is_pressed(WGF_KEY_ESCAPE)) {
        wgf_app_quit()
    }
}

[export]
def main() {
    print("run this with build/asteroids (libwgf's daslang host), not daslang\n")
}
