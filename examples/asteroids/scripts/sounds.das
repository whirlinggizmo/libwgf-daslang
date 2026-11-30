options gen2
module sounds

// Asteroids' sounds (assets/sounds/, Ogg Vorbis) and the voices that play them: a few
// voices of each, taken in turn, so a quick second shot doesn't cut off the first.

require wgf
require wgf_runtime

struct SoundPool {
    voices : uint[4]
    count : int
    next : int
}

var fire : SoundPool
var bang_large : SoundPool
var bang_medium : SoundPool
var bang_small : SoundPool
var extra_life : SoundPool
var start : SoundPool
var game_over : SoundPool
var private thrust_voice : uint

def private make_pool(name : string; count : int; volume : float) : SoundPool {
    var pool : SoundPool
    let sound = wgf_sound_create("sounds/{name}.ogg")
    pool.count = count
    for (i in range(count)) {
        pool.voices[i] = wgf_voice_create(sound)
        wgf_voice_set_volume(pool.voices[i], volume)
    }
    wgf_resource_release(sound) // the voices hold their own
    return pool
}

def sounds_init() {
    fire = make_pool("fire", 4, 0.5)
    bang_large = make_pool("bang_large", 3, 0.8)
    bang_medium = make_pool("bang_medium", 3, 0.7)
    bang_small = make_pool("bang_small", 3, 0.6)
    extra_life = make_pool("extra_life", 1, 0.7)
    start = make_pool("start", 1, 0.6)
    game_over = make_pool("game_over", 1, 0.7)

    let thrust = wgf_sound_create("sounds/thrust.ogg")
    thrust_voice = wgf_voice_create(thrust)
    wgf_voice_set_loop(thrust_voice, true)
    wgf_voice_set_volume(thrust_voice, 0.45)
    wgf_resource_release(thrust)
}

def sounds_play(var pool : SoundPool) {
    let i = pool.next
    pool.next = (i + 1) % pool.count
    wgf_voice_stop(pool.voices[i])
    wgf_voice_play(pool.voices[i])
}

def sounds_thrust(on : bool) {
    if (on) {
        wgf_voice_play(thrust_voice)
    } else {
        wgf_voice_stop(thrust_voice)
    }
}

// ---- across a reload: libwgf keeps the voices, the new script their handles ----

def private keep(key : string; pool : SoundPool) {
    runtime_store_int("{key}.count", pool.count)
    runtime_store_int("{key}.next", pool.next)
    for (i in range(pool.count)) {
        runtime_store_int("{key}.{i}", int(pool.voices[i]))
    }
}

def private take(key : string; var pool : SoundPool) {
    pool.count = runtime_load_int("{key}.count", 0)
    pool.next = runtime_load_int("{key}.next", 0)
    for (i in range(pool.count)) {
        pool.voices[i] = uint(runtime_load_int("{key}.{i}", 0))
    }
}

def sounds_store() {
    keep("fire", fire)
    keep("bang_large", bang_large)
    keep("bang_medium", bang_medium)
    keep("bang_small", bang_small)
    keep("extra_life", extra_life)
    keep("start", start)
    keep("game_over", game_over)
    runtime_store_int("thrust", int(thrust_voice))
}

def sounds_load() {
    take("fire", fire)
    take("bang_large", bang_large)
    take("bang_medium", bang_medium)
    take("bang_small", bang_small)
    take("extra_life", extra_life)
    take("start", start)
    take("game_over", game_over)
    thrust_voice = uint(runtime_load_int("thrust", 0))
}
