options gen2

// The daslang binding's test (tools/check.py): each way a type crosses,
// through calls that don't require a window. main() prints the verdict and returns true on PASS.

require wgf

var failures : int

def check(ok : bool; what : string) {
    if (!ok) {
        print("daslang binding test: FAIL {what}\n")
        failures++
    }
}

[export]
def main() : bool {
    // an enum value and a stock color, both constants: an enum crosses as int, a color as uint
    check(wgf_color_get(WGF_COLOR_STOCK_RED) == WGF_COLOR_RED, "the stock red is WGF_COLOR_RED")
    check(wgf_color_get_red(wgf_color_make(12, 34, 56, 255)) == 12, "a color's red")
    check((WGF_WINDOW_FLAG_MSAA | WGF_WINDOW_FLAG_VSYNC_OFF) == 6u, "flags are uint, and combine with |")

    // a vector given by value: float2
    let cs = wgf_trig_cos_sin(0.0)
    check(cs.x == 1.0 && cs.y == 0.0, "cos and sin of 0 are (1, 0)")

    // an array the call reads (const float *), passed by address: x and y in turn, 8 floats
    var square = fixed_array(0.0, 0.0, 2.0, 0.0, 2.0, 2.0, 0.0, 2.0)
    check(wgf_collide2d_point_in_polygon(1.0, 1.0, unsafe(addr(square[0])), 8), "a point inside a square")
    check(!wgf_collide2d_point_in_polygon(3.0, 1.0, unsafe(addr(square[0])), 8), "a point outside it")

    // an out-parameter (float *): the call writes it
    var hit = fixed_array(0.0, 0.0, 0.0, 0.0)
    check(wgf_collide2d_rect_rect(0.0, 0.0, 2.0, 2.0, 1.0, 0.0, 2.0, 2.0, unsafe(addr(hit[0])), 4),
          "two overlapping rectangles")

    // a handle: uint, 0 for none (generators exist once the library starts, which this test doesn't)
    check(wgf_rng_get_global() == 0u, "the global generator is 0 before the library starts")
    check(wgf_rng_create(42) == 0u, "a generator isn't made before the library starts")
    check(!wgf_rng_destroy(0u), "0 isn't a generator to destroy")

    // physics2d (Box2D): a setter's bool, and a vector returned by value (float2); off until enabled
    check(!wgf_app_is_physics2d_enabled(), "physics2d off before its enable")
    check(wgf_app_enable_physics2d(), "physics2d enabled")
    check(wgf_physics2d_set_units_per_meter(32.0), "units per meter set before physics starts")
    check(wgf_physics2d_get_units_per_meter() == 32.0, "units per meter read back")
    check(wgf_physics2d_set_gravity(0.0, 500.0), "gravity set, which starts physics")
    let gravity = wgf_physics2d_get_gravity()
    check(gravity.x == 0.0 && gravity.y == 500.0, "gravity read back as float2")
    check(!wgf_physics2d_set_units_per_meter(64.0), "units per meter refused once physics has started")
    check(WGF_BODY2D_TYPE_CHARACTER == 4, "the character body type is 4")

    if (failures == 0) {
        print("daslang binding test: PASS\n")
    }
    return failures == 0
}
