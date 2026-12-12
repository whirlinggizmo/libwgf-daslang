# Grades: daslang.002

| # | item | grade | seen |
|---|---|---|---|
| 1 | Window 1280x720, resizable, framed, HUD at edges | met | configure() 1794-1797 sets 1280x720, resizable, EXPAND presentation; update_camera 1727 pulls back for narrow windows; HUD placed from safe_visible (draw_hud 1543) |
| 2 | Title | met | title.png: "WARDENS", "Best: 0:26", Play and Quit, warden whole, standing in idle pose with sword at her hand; pface turns at 0.6 rad/s (main.das:1873) |
| 3 | Play fullscreen; Quit ends | met | ui_title 1614 wgf_window_request_fullscreen(true); 1618 wgf_app_quit() |
| 4 | Pause: Resume/Restart/Title, volume slider, saved | met | pause.png shows panel, "Volume 80%" slider, three buttons; Esc/P at 1851-1865; save_now writes "{best} {volume}" (282), read back by poll_save (288) |
| 5 | Game over | met | late.png: Time survived 0:14, Level 1, Enemies defeated 3, Restart/Title; ui_over 1696 "A new best!" when new_best |
| 6 | Ground 40x40 with grid, low walls | met | play shots show grid and low wall pieces along the edge; ground.glsl grid; px/pz clamped to ARENA (1470-1472), enemies clamped too (1069) |
| 7 | Camera ~55 deg from 14 m, smooth, sun and fill | met | offset (0,11.47,8.03) = 14 m at 55 deg (363), follow smoothing 5; sun 2.6 plus fill 0.6 directional lights (347-357) |
| 8 | Warden from four Adventurer parts on one skeleton | met | make_player 471-477 builds four Adventurer parts sharing Animations.glb clips; title.png/play shots show a complete, correctly posed body |
| 9 | Moving: keys, stick, 5 m/s, no diagonal boost, faces motion | met | input_move 676-704 normalizes length>1; speed*dt (1466); pface lerps to atan2(mv) (1468); move.png shows her running right |
| 10 | Touch stick | met | update_touch 722-762: stick starts on press in play area not on buttons, feeds input_move (694), cleared on release; drawn 1588 |
| 11 | Touch buttons | met | pause button top right and switch bottom right once has_gun (drawn 1578-1587); presses on them never start the stick (736-740); menus use wgf_ui |
| 12 | Animations | met | player_anim 596-638 picks Idle/Run/Sword_Slash/Gun_Shoot/HitRecieve/Death by state; clips found by "CharacterArmature|" names (542-547); no shot contradicts |
| 13 | Attack from waist up while moving | met | player_anim 621-628 plays the attack as a layer on "Abdomen" over Run on all parts and weapons |
| 14 | 0.2 s blends | met | warden: pplay_all(want, 0.2) 618 and layer fades 0.2 (624, 631); enemies use 0.05/0.1 for hit/death (948, 961) but spec section is the warden's |
| 15 | Materials as authored | met | warden parts keep their glTF materials (no override), shaded with varied surfaces in title.png; only enemies use the custom shader |
| 16 | Weapon in right hand following | met | title.png: sword at her right hand; Sword/Gun models carry the same clips and are played in step with the parts (pplay_all 588-594) |
| 17 | Sword | met | sword_strike 1100-1130: reach 2+0.5n, dot>=0.5 (120 deg arc), 10+5n damage, interval 0.8 (1090) |
| 18 | Gun | met | gun_fire 1132-1169: nearest in 12 m, dot>=0.7071 (90 deg), interval 0.5; shot 20 m/s stepped in 0.25 m increments, stops on first enemy, 6 damage (1203-1238); unlit glowing sphere |
| 19 | Both weapons | met | apply_card gun sets held=1 (1347); Q, bumpers or touch toggle held (1860-1863); show_weapon swaps visible model |
| 20 | Health 100, bar above head | met | play.png red bar above her head, projected from world point at 2.15 m each frame (1571-1576) |
| 21 | Enemies: other outfits, red, running | met | crowd.png/play-later.png: red-tinted figures in other outfits running (merged parts of outfits 1-9, tint 255,95,85, A_RUN); bodies intact, some dark but red |
| 22 | Spawning, 2.5 m/s, pushing apart | met | spawn_one 834 places at edge, retries for off-screen, else warns; ENEMY_SPEED 2.5; pairwise separation 1033-1053; crowd.png shows spread crowd |
| 23 | Contact, health, hit/death, sinking | met | 8*touching*dt*armor (1078); hp 20+5 per minute (822); HitRecieve (961) and Death (948); sinks after 1.1 s, gone at 2.0 (998-1003) |
| 24 | Waves | met | enemy_cap 776: 5 + 10*int(t/30) capped at 200; enemies=N fixes cap (773) |
| 25 | Gems | met | drop_gem 913 on kill; small green unlit octahedron spinning (1249, 1272); flies within 3 m (+feet) (1243-1255); xp++ (1262) |
| 26 | Death bursts | met | kill_enemy 946-947 bursts 40 red sparks; emitter ADD alpha, life 0.6, gravity, max 2000 (441-450); red sparks near her in crowd.png |
| 27 | Target ring | met | ring.glsl from world_pos.xz around warden, radius 2+0.5*reach (1522), pulse sin(time*2pi), thin; ring visible in play.png/move.png |
| 28 | Spawn warnings | met | warning.glsl fills from middle by wgf_instance_value; update_warns 882 sets 0..1 over 1 s then spawns; no circle caught in shots but code is sound |
| 29 | Hit flash | met | enemy.glsl mixes to white by instance value on lit, tinted albedo; hurt_enemy sets 1.0 for flash_t 0.1 (959-960, 1008-1013) while hit animation plays |
| 30 | XP bar, level thresholds | met | draw_hud 1547-1551 bar with "Lv"; xp_needed = 5*level (1279): 5 for level 2, then +5 each; play-later.png bar 3/5 filled |
| 31 | Level up | met | check_level 1367 suspends loop, offers three cards in modal of wgf_ui_tile with icon, name, text; wgf_ui handles click/focus/Enter; no shot of cards |
| 32 | The cards | met | make_card 1304-1317 and apply_card 1338-1350 give Sharper blade +5, Quick hands x0.85, Long reach +0.5, Gun once, More bullets (extra shots at next nearest) |
| 33 | Gear | met | make_gear_card 1291 picks outfit not worn, "Witch Head" style name and outfit icon; swap_part/finish_swaps 642-669 syncs animation before swap; bonuses 1353-1363 |
| 34 | Nine-slice skins | met | title.png/pause.png: panel and buttons drawn from panel.png/button.png with 16/14 px borders, corners crisp (make_ui_style 317-327) |
| 35 | HUD | met | play shots: XP bar with Lv, time top left, Defeated and fps top right, four gear icons and sword icon at bottom; all 2D |
| 36 | Sound | met | slash (1127), shot (1166), hit (1082), gem (1263), level (1374) played; music looped on music bus, volume 0.5 while paused (1858); master volume via wgf_audio_set_volume |
| 37 | Run options | met | init 1807-1811 reads seed (seeds global RNG) and enemies via wgf_app_get_option; crowd.png shows --enemies=200 took effect |

met: 37, wrong: 0, missing: 0, can't tell: 0
