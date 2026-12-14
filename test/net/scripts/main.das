options gen2

require wgf
require strings

// The binding's network check (tools/check.py): a client of libwgf's test server, wgf-echo.
//
//     net_check --ws=ws://127.0.0.1:N/ --wt=https://127.0.0.1:N/ --hash=<SHA-256>
//
// Over WebSocket, the text "hello" echoed, then "close" ends it with 4000 "bye". Over WebTransport,
// the message "hello" and a datagram echoed, then the datagram "close" ends it with 7 "bye". It
// prints "net check: PASS", or "net check: FAIL <what>", and quits.

let TIMEOUT = 20.0lf // seconds for all of it
let RESEND = 0.1lf   // seconds between datagrams, which may be lost

var websocket : uint
var session : uint
var started : double
var finished : bool

var ws_sent : bool
var ws_echoed : bool
var ws_closed : bool

var wt_sent : bool
var wt_echoed : bool
var datagram_echoed : bool
var wt_closing : bool
var wt_closed : bool
var datagram_at : double

def argument(name : string) : string {
    for (arg in get_command_line_arguments()) {
        if (starts_with(arg, name)) {
            return slice(arg, length(name))
        }
    }
    return ""
}

def finish(verdict : string) {
    if (!finished) {
        finished = true
        print("net check: {verdict}\n")
        wgf_app_quit()
    }
}

// `text`'s bytes, for a call that accepts bytes
def bytes(text : string) : array<uint8> {
    var out : array<uint8>
    for (c in text) {
        out |> push(uint8(c))
    }
    return <- out
}

// whether the bytes libwgf returned are `text`'s
def holds(data : uint8 const?; size : int; text : string) : bool {
    if (data == null || size != length(text)) {
        return false
    }
    for (i in range(size)) {
        if (int(unsafe(data[i])) != character_at(text, i)) {
            return false
        }
    }
    return true
}

def send_message(text : string) : bool {
    var b <- bytes(text)
    return wgf_webtransport_send_message(session, unsafe(addr(b[0])), length(b))
}

def send_datagram(text : string) : bool {
    var b <- bytes(text)
    return wgf_webtransport_send_datagram(session, unsafe(addr(b[0])), length(b))
}

def step_websocket() {
    let status = wgf_websocket_get_status(websocket)
    if (status == WGF_WEBSOCKET_STATUS_OPEN && !ws_sent) {
        ws_sent = wgf_websocket_send_text(websocket, "hello")
        if (!ws_sent) {
            finish("FAIL the WebSocket's text wasn't sent")
        }
    }
    while (wgf_websocket_pop_message(websocket)) {
        if (wgf_websocket_is_text(websocket) && wgf_websocket_get_text(websocket) == "hello") {
            ws_echoed = true
            wgf_websocket_send_text(websocket, "close")
        } else {
            finish("FAIL the WebSocket echoed \"{wgf_websocket_get_text(websocket)}\", not \"hello\"")
        }
    }
    if (status == WGF_WEBSOCKET_STATUS_CLOSED && !ws_closed) {
        let code = wgf_websocket_get_close_code(websocket)
        let reason = wgf_websocket_get_close_reason(websocket)
        if (ws_echoed && code == 4000 && reason == "bye") {
            ws_closed = true
        } else {
            finish("FAIL the WebSocket closed with {code} \"{reason}\" (echoed: {ws_echoed})")
        }
    }
}

def step_webtransport(now : double) {
    let status = wgf_webtransport_get_status(session)
    if (status == WGF_WEBTRANSPORT_STATUS_OPEN) {
        if (!wt_sent) {
            wt_sent = send_message("hello")
            if (!wt_sent) {
                finish("FAIL the WebTransport message wasn't sent")
            }
        }
        if (now - datagram_at >= RESEND && (!datagram_echoed || wt_closing)) {
            datagram_at = now
            send_datagram(wt_closing ? "close" : "ping")
        }
    }
    while (wgf_webtransport_pop_message(session)) {
        if (holds(wgf_webtransport_get_data(session), wgf_webtransport_get_data_size(session), "hello")) {
            wt_echoed = true
        } else {
            finish("FAIL the WebTransport message echoed isn't \"hello\"")
        }
    }
    while (wgf_webtransport_pop_datagram(session)) {
        if (holds(wgf_webtransport_get_data(session), wgf_webtransport_get_data_size(session), "ping")) {
            datagram_echoed = true
        }
    }
    if (wt_echoed && datagram_echoed && !wt_closing) {
        wt_closing = true
        datagram_at = 0.0lf
    }
    if (status == WGF_WEBTRANSPORT_STATUS_CLOSED && !wt_closed) {
        let code = wgf_webtransport_get_close_code(session)
        let reason = wgf_webtransport_get_close_reason(session)
        if (wt_closing && code == 7 && reason == "bye") {
            wt_closed = true
        } else {
            finish("FAIL the WebTransport session closed with {code} \"{reason}\" (message echoed: {wt_echoed}, "
                + "datagram echoed: {datagram_echoed})")
        }
    }
}

[export]
def init() {
    let ws = argument("--ws=")
    let wt = argument("--wt=")
    let hash = argument("--hash=")
    if (ws == "" || wt == "" || hash == "") {
        finish("FAIL expected --ws=, --wt= and --hash=")
        return
    }
    websocket = wgf_websocket_create(ws)
    session = wgf_webtransport_create(wt, hash)
    if (websocket == 0u || session == 0u) {
        finish("FAIL a client wasn't created (WebSocket {websocket}, WebTransport {session})")
    }
    started = wgf_time_get_seconds()
}

[export]
def frame() {
    if (finished) {
        return
    }
    let now = wgf_time_get_seconds()
    step_websocket()
    step_webtransport(now)
    if (ws_closed && wt_closed) {
        finish("PASS")
    } elif (now - started > TIMEOUT) {
        finish("FAIL timed out: WebSocket sent {ws_sent}, echoed {ws_echoed}; WebTransport sent {wt_sent}, "
               + "message echoed {wt_echoed}, datagram echoed {datagram_echoed}, closing {wt_closing}")
    }
}

[export]
def shutdown() {
    wgf_websocket_destroy(websocket)
    wgf_webtransport_destroy(session)
}
